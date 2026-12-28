
import os
import streamlit as st
from pathlib import Path
from dotenv import load_dotenv
from uuid import uuid4
import asyncio
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEYS = [
    "GROQ_API_KEY",
    "SUPABASE_URL",
    "SUPABASE_KEY",
    "SMTP_HOST",
    "SMTP_PORT",
    "SMTP_EMAIL",
    "SMTP_APP_PASSWORD",
    "ADMIN_USERNAME",
    "ADMIN_PASSWORD_HASH",
]

for key in SECRET_KEYS:
    if key in st.secrets:
        os.environ[key] = str(st.secrets[key]).strip()

url = os.getenv("SUPABASE_URL", "")

st.write("Supabase URL exists:", bool(url))
st.write("Starts with https://:", url.startswith("https://"))
st.write("URL length:", len(url))
st.write("URL contains spaces:", " " in url)

from src.agents.support_agent import run_agent, resume_agent
st.set_page_config(
    page_title="Company AI Assistant",
    page_icon="🤖",
    layout="wide"
)


# ---------------- AUTHENTICATION ----------------

def authenticate(username, password):
    admin_username = st.secrets("ADMIN_USERNAME")
    admin_password = st.secrets("ADMIN_PASSWORD")

    return (
        username.strip() == admin_username
        and password == admin_password
    )
    
    
def get_approval_message(result):
    approval = result.get("approval_result", {})
    status = approval.get("status", "unknown")

    if status == "approved":
        return "✅ Email approved and sent successfully."

    if status == "rejected":
        return "❌ Email rejected. It was not sent."

    return f"Approval workflow status: {status}"
def login_page():
    st.title("Company AI Assistant")
    st.subheader("Admin Login")

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")

        if submitted:
            if authenticate(username, password):
                st.session_state.admin = username.strip()
                st.rerun()
            else:
                st.error("Invalid credentials.")


# ---------------- SESSION INITIALIZATION ----------------

def initialize_session():
    if "thread_id" not in st.session_state:
        st.session_state.thread_id = str(uuid4())

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "pending_approval" not in st.session_state:
        st.session_state.pending_approval = None


# ---------------- HELPERS ----------------

def extract_interrupt(result):
    interruptions = result.get("__interrupt__", [])

    if not interruptions:
        return None

    interrupt = interruptions[0]

    return getattr(interrupt, "value", interrupt)


def extract_response(result):
    messages = result.get("messages", [])

    for message in reversed(messages):
        if getattr(message, "type", "") == "ai":
            if message.content:
                return message.content

    return "Your request has been processed."


# ---------------- MAIN APPLICATION ----------------

def main():
    initialize_session()

    st.title("🤖 Company AI Assistant")

    with st.sidebar:
        st.success(f"Logged in as {st.session_state.admin}")

        if st.button("Logout"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

        if st.button("New Conversation"):
            st.session_state.thread_id = str(uuid4())
            st.session_state.messages = []
            st.session_state.pending_approval = None
            st.rerun()

    # Display chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Chat input
    query = st.chat_input(
        "Ask your company support assistant...",
        disabled=st.session_state.pending_approval is not None
    )

    if query:
        st.session_state.messages.append({
            "role": "user",
            "content": query
        })

        with st.chat_message("user"):
            st.markdown(query)

        with st.chat_message("assistant"):
            with st.spinner("Processing your request..."):
                try:
                    result = asyncio.run(
                        run_agent(
                            query,
                            st.session_state.thread_id
                        )
                    )

                    interrupt_data = extract_interrupt(result)

                    if interrupt_data:
                        st.session_state.pending_approval = interrupt_data
                        st.rerun()

                    response = extract_response(result)
                    st.markdown(response)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": response
                    })

                except Exception as error:
                    st.error(f"Error: {error}")

    # ---------------- HITL APPROVAL ----------------

    pending = st.session_state.pending_approval

    if pending:
        st.divider()

        st.warning("🔔 Human approval required")

        st.subheader("Review Email Draft")

        st.write("**Recipient:**", pending.get("recipient"))
        st.write("**Subject:**", pending.get("subject"))

        st.text_area(
            "Email Content",
            value=pending.get("body", ""),
            height=250,
            disabled=True
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.button("✅ Approve and Send", use_container_width=True):
                with st.spinner("Sending approved email..."):
                    try:
                        result = asyncio.run(
                        resume_agent(
                            st.session_state.thread_id,
                            True,
                            st.session_state.admin
                        )
                        )

                        st.session_state.pending_approval = None

                        message = get_approval_message(result)

                        st.session_state.messages.append({
    "role": "assistant",
    "content": message
                        })

                        st.success(message)
                        st.rerun()

                    except Exception as error:
                        st.error(f"Approval failed: {error}")

        with col2:
            if st.button("❌ Reject Email", use_container_width=True):
                with st.spinner("Rejecting email..."):
                    try:
                        result = asyncio.run(
                            resume_agent(
                                st.session_state.thread_id,
                                False,
                                st.session_state.admin
                            )
                        )

                        st.session_state.pending_approval = None

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": "Email rejected. No email should be sent."
                        })

                        st.info("Email rejected.")
                        st.rerun()

                    except Exception as error:
                        st.error(f"Rejection failed: {error}")




if "admin" not in st.session_state:
    login_page()
else:
    main()
