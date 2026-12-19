import os

import requests
import streamlit as st

from dotenv import load_dotenv


import os
import sys
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv


# Add project root to Python import path
PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from app.services.auth_service import login_user

load_dotenv()
def get_config(key, default=None):
    try:
        if key in st.secrets:
            return st.secrets[key]
    except FileNotFoundError:
        pass

    return os.getenv(key, default)

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


st.set_page_config(
    page_title="Secure IT Asset Approval",
    layout="wide"
)

st.title("Secure IT Asset Approval Dashboard")


# Login session
if "access_token" not in st.session_state:
    st.session_state.access_token = None

if "user_email" not in st.session_state:
    st.session_state.user_email = None


# Login form
if not st.session_state.access_token:

    st.subheader("Approver Login")

    with st.form("login_form"):

        email = st.text_input("Email")

        password = st.text_input(
            "Password",
            type="password"
        )

        login_clicked = st.form_submit_button("Login")

    if login_clicked:

        try:
            result = login_user(email, password)

            st.session_state.access_token = result["access_token"]
            st.session_state.user_email = result["email"]

            st.rerun()

        except Exception:
            st.error("Login failed. Check your credentials.")

    st.stop()


# Authenticated dashboard
st.success(
    f"Signed in as {st.session_state.user_email}"
)

if st.button("Logout"):
    st.session_state.access_token = None
    st.session_state.user_email = None
    st.rerun()


headers = {
    "Authorization": (
        f"Bearer {st.session_state.access_token}"
    )
}


# Fetch assigned pending requests
try:

    response = requests.get(
        f"{API_BASE_URL}/approval/pending",
        headers=headers,
        timeout=30
    )

    if response.status_code == 401:
        st.session_state.access_token = None
        st.error("Session expired. Please log in again.")
        st.stop()

    if response.status_code == 403:
        st.error("You are not authorized to approve requests.")
        st.stop()

    response.raise_for_status()

    pending_requests = response.json()

except requests.exceptions.RequestException:
    st.error("Unable to load pending requests.")
    st.stop()


st.subheader("My Pending Requests")

if not pending_requests:
    st.info("No pending requests assigned to you.")

else:

    for request in pending_requests:

        with st.expander(
            f"Request #{request['id']} - "
            f"{request['asset_type']}"
        ):

            st.write(
                "Employee:",
                request["employee_name"]
            )

            st.write(
                "Department:",
                request["department"]
            )

            st.write(
                "Quantity:",
                request["quantity"]
            )

            st.write(
                "Estimated Cost:",
                request["estimated_cost"]
            )

            st.write(
                "Reason:",
                request["reason"]
            )

            st.write(
                "AI Eligible:",
                request["ai_eligible"]
            )

            with st.form(
                f"decision_{request['id']}"
            ):

                decision = st.radio(
                    "Decision",
                    ["APPROVED", "REJECTED"]
                )

                comments = st.text_area(
                    "Comments"
                )

                submitted = st.form_submit_button(
                    "Submit Decision"
                )

            if submitted:

                try:

                    result = requests.post(
                        f"{API_BASE_URL}/approval/decision",
                        headers=headers,
                        json={
                            "request_id": request["id"],
                            "decision": decision,
                            "comments": comments
                        },
                        timeout=30
                    )

                    if result.status_code == 401:
                        st.session_state.access_token = None
                        st.error(
                            "Session expired. Please log in again."
                        )
                        st.stop()

                    if result.status_code == 403:
                        st.error(
                            "You are not authorized to approve this request."
                        )
                        st.stop()

                    if result.status_code == 409:
                        st.error(
                            result.json().get(
                                "detail",
                                "Approval conflict"
                            )
                        )
                        st.stop()

                    result.raise_for_status()

                    st.success(
                        "Decision recorded successfully."
                    )

                    st.rerun()

                except requests.exceptions.RequestException:
                    st.error(
                        "Unable to submit approval decision."
                    )
