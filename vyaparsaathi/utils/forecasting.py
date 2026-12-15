"""
Sales / revenue forecasting.

Tries Prophet first (if installed in the environment). If Prophet is not
available, or fails for any reason, falls back to a dependency-light
statistical method: Holt-Winters exponential smoothing (statsmodels) when
there's enough history for the requested seasonality, otherwise a linear
trend + seasonal-index model. The rest of the app never needs to know which
method ran -- `run_forecast` always returns the same shape of result.
"""

import numpy as np
import pandas as pd

try:
    from prophet import Prophet
    _PROPHET_AVAILABLE = True
except Exception:
    _PROPHET_AVAILABLE = False

try:
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    _STATSMODELS_AVAILABLE = True
except Exception:
    _STATSMODELS_AVAILABLE = False


FREQ_MAP = {"Daily": "D", "Weekly": "W", "Monthly": "MS"}
SEASON_LENGTH = {"D": 7, "W": 13, "MS": 12}  # weekly/quarterly/yearly-ish cycles


def aggregate_series(df: pd.DataFrame, value_col: str, freq: str) -> pd.Series:
    s = df.set_index("date")[value_col].resample(freq).sum()
    return s


def _fallback_linear_seasonal(series: pd.Series, periods: int, season_len: int):
    y = series.values.astype(float)
    n = len(y)
    x = np.arange(n)

    if n >= 2:
        slope, intercept = np.polyfit(x, y, 1)
    else:
        slope, intercept = 0.0, (y[0] if n else 0.0)
    trend = slope * x + intercept

    if n >= season_len * 2:
        detrended = y - trend
        season_idx = np.zeros(season_len)
        counts = np.zeros(season_len)
        for i in range(n):
            season_idx[i % season_len] += detrended[i]
            counts[i % season_len] += 1
        season_idx = np.divide(season_idx, counts, out=np.zeros_like(season_idx), where=counts > 0)
        season_idx -= season_idx.mean()
    else:
        season_idx = np.zeros(season_len)

    fitted = trend + np.array([season_idx[i % season_len] for i in range(n)])
    resid_std = float(np.std(y - fitted)) if n > 1 else float(np.std(y)) if n else 0.0

    future_x = np.arange(n, n + periods)
    future_trend = slope * future_x + intercept
    future_season = np.array([season_idx[i % season_len] for i in future_x])
    yhat = np.clip(future_trend + future_season, 0, None)

    return yhat, resid_std, "Trend + Seasonal Index (fallback)"


def _fallback_holtwinters(series: pd.Series, periods: int, season_len: int):
    y = series.values.astype(float)
    y_safe = np.where(y <= 0, 0.01, y)  # HW multiplicative needs strictly positive values
    seasonal = "add"
    try:
        model = ExponentialSmoothing(
            y_safe, trend="add", seasonal=seasonal, seasonal_periods=season_len,
            initialization_method="estimated",
        )
        fit = model.fit(optimized=True)
        yhat = np.clip(fit.forecast(periods), 0, None)
        resid_std = float(np.std(fit.resid))
        return yhat, resid_std, "Holt-Winters Exponential Smoothing"
    except Exception:
        return _fallback_linear_seasonal(series, periods, season_len)


def _prophet_forecast(series: pd.Series, periods: int, freq: str):
    dfp = pd.DataFrame({"ds": series.index, "y": series.values})
    m = Prophet(
        yearly_seasonality=len(series) >= 60,
        weekly_seasonality=(freq == "D"),
        daily_seasonality=False,
        interval_width=0.9,
    )
    m.fit(dfp)
    future = m.make_future_dataframe(periods=periods, freq=freq)
    fcst = m.predict(future)
    tail = fcst.tail(periods)
    yhat = np.clip(tail["yhat"].values, 0, None)
    lower = np.clip(tail["yhat_lower"].values, 0, None)
    upper = np.clip(tail["yhat_upper"].values, 0, None)
    return yhat, lower, upper, "Prophet"


def run_forecast(df: pd.DataFrame, value_col: str, freq_label: str, periods: int):
    """
    Returns a dict:
        history: pd.Series (aggregated actuals)
        forecast_dates: DatetimeIndex
        yhat, yhat_lower, yhat_upper: np.ndarray
        method: str
        accuracy: dict with mape (or None if not computable)
    """
    freq = FREQ_MAP[freq_label]
    series = aggregate_series(df, value_col, freq)
    series = series.asfreq(freq, fill_value=0)
    season_len = SEASON_LENGTH[freq]

    method = None
    lower = upper = None

    if _PROPHET_AVAILABLE and len(series) >= 10:
        try:
            yhat, lower, upper, method = _prophet_forecast(series, periods, freq)
        except Exception:
            yhat = None
    else:
        yhat = None

    if yhat is None:
        if _STATSMODELS_AVAILABLE and len(series) >= season_len * 2:
            yhat, resid_std, method = _fallback_holtwinters(series, periods, season_len)
        else:
            yhat, resid_std, method = _fallback_linear_seasonal(series, periods, season_len)
        z = 1.64  # ~90% interval
        lower = np.clip(yhat - z * resid_std, 0, None)
        upper = yhat + z * resid_std

    future_dates = pd.date_range(series.index.max() + series.index.freq, periods=periods, freq=freq)

    accuracy = _backtest_accuracy(series, freq, season_len)

    return {
        "history": series,
        "forecast_dates": future_dates,
        "yhat": yhat,
        "yhat_lower": lower,
        "yhat_upper": upper,
        "method": method,
        "accuracy": accuracy,
    }


def _backtest_accuracy(series: pd.Series, freq: str, season_len: int, holdout_frac: float = 0.15):
    """Simple holdout backtest to give the user a rough accuracy indicator."""
    n = len(series)
    holdout = max(int(n * holdout_frac), 1)
    if n - holdout < max(season_len, 5):
        return None
    train = series.iloc[:-holdout]
    test = series.iloc[-holdout:]
    try:
        if _STATSMODELS_AVAILABLE and len(train) >= season_len * 2:
            yhat, _, _ = _fallback_holtwinters(train, holdout, season_len)
        else:
            yhat, _, _ = _fallback_linear_seasonal(train, holdout, season_len)
        actual = test.values.astype(float)
        mask = actual != 0
        if mask.sum() == 0:
            return None
        mape = float(np.mean(np.abs((actual[mask] - yhat[mask]) / actual[mask])) * 100)
        return {"mape": round(mape, 1), "holdout_periods": holdout}
    except Exception:
        return None


def forecasting_method_name() -> str:
    if _PROPHET_AVAILABLE:
        return "Prophet"
    if _STATSMODELS_AVAILABLE:
        return "Holt-Winters (statsmodels) with linear-seasonal fallback"
    return "Linear trend + seasonal index (built-in fallback)"
