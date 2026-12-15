import os
import streamlit as st
import pandas as pd

from utils.chatbot import answer_question, EXAMPLE_QUESTIONS


def render(df: pd.DataFrame):
    st.title("Ask VyaparSaathi")
    st.caption("Chat with your business data in plain English (or Hinglish!).")

    has_key = bool(os.environ.get("OPENAI_API_KEY"))
    if not has_key:
        st.info(
            "Running in offline rule-based mode (no OPENAI_API_KEY set). I can still answer questions about "
            "revenue, profit, margin, top products/customers, growth and more.",
            icon="⚙️",
        )

    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    with st.expander("💡 Example questions"):
        for q in EXAMPLE_QUESTIONS:
            if st.button(q, key=f"ex_{q}"):
                st.session_state["chat_pending"] = q

    for turn in st.session_state["chat_history"]:
        with st.chat_message(turn["role"]):
            st.markdown(turn["content"])

    pending = st.session_state.pop("chat_pending", None)
    user_input = st.chat_input("Ask about your revenue, top products, margins, customers...")
    question = pending or user_input

    if question:
        st.session_state["chat_history"].append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                answer, source = answer_question(df, question, st.session_state["chat_history"][:-1])
            st.markdown(answer)
            st.caption(f"Source: {source}")

        st.session_state["chat_history"].append({"role": "assistant", "content": answer})

    if st.session_state["chat_history"]:
        if st.button("Clear conversation"):
            st.session_state["chat_history"] = []
            st.rerun()
