import pandas as pd
import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="ClarifySQL", page_icon="🔎", layout="wide")
st.title("🔎 ClarifySQL")
st.caption("Ask questions in English. If your question is vague, I'll ask before guessing.")

# --- session state (Streamlit reruns the script on every click) ---
if "result" not in st.session_state:
    st.session_state.result = None
if "question" not in st.session_state:
    st.session_state.question = ""


def call_api(path: str, payload: dict):
    try:
        r = requests.post(f"{API_URL}{path}", json=payload, timeout=60)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("Cannot reach the API. Is `uvicorn app.api.main:app --reload` running?")
    except requests.exceptions.HTTPError as e:
        st.error(f"API error: {e.response.status_code} {e.response.text}")
    except requests.exceptions.Timeout:
        st.error("The request timed out. Try again.")
    return None


def ask():
    q = st.session_state.question_input.strip()
    if len(q) < 3:
        st.warning("Please type a question (at least 3 characters).")
        return
    st.session_state.question = q
    with st.spinner("Thinking..."):
        st.session_state.result = call_api("/ask", {"question": q})


def clarify(answer: str):
    res = st.session_state.result
    with st.spinner("Generating SQL..."):
        st.session_state.result = call_api("/clarify", {
            "question": st.session_state.question,
            "clarifying_question": res["question"],
            "answer": answer,
        })


# --- input ---
st.text_input("Your question", key="question_input",
              placeholder="e.g. What is our revenue?", on_change=ask)
st.button("Ask", on_click=ask, type="primary")

# --- output ---
res = st.session_state.result
if res:
    status = res["status"]

    if status == "needs_clarification":
        st.info(f"**I need one detail first:** {res['question']}")
        for i, opt in enumerate(res["options"]):
            st.button(opt, key=f"opt_{i}", on_click=clarify, args=(opt,))
        custom = st.text_input("...or type your own answer", key="custom_answer")
        if st.button("Submit my answer") and custom.strip():
            clarify(custom.strip())
            st.rerun()

    elif status == "unanswerable":
        st.warning(f"I can't answer this from the database: {res['question']}")

    elif status == "error":
        st.error(res["error"])
        if res["sql"]:
            st.code(res["sql"], language="sql")

    elif status == "ready":
        st.success(f"Answering: **{res['clarified_question']}**")
        st.code(res["sql"], language="sql")
        df = pd.DataFrame(res["rows"], columns=res["columns"])
        st.dataframe(df, use_container_width=True)
        st.caption(f"{len(df)} row(s)")