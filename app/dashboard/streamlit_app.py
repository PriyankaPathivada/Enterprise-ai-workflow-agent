import streamlit as st
import requests


API_URL = "http://127.0.0.1:8000/asset-request"


st.set_page_config(
    page_title="Enterprise AI Workflow Agent",
    page_icon="💻",
    layout="centered"
)


st.title("Enterprise AI Workflow Automation Agent")

st.subheader("IT Asset Provisioning Request")

st.write(
    "Submit IT asset requests for your department."
)


with st.form("asset_request_form"):

    employee_name = st.text_input("Employee Name")

    department = st.selectbox(
        "Department",
        ["Engineering", "Finance", "HR", "Operations", "IT"]
    )

    asset_type = st.selectbox(
        "Asset Type",
        ["Laptop", "Monitor", "Keyboard", "Mouse", "Headset"]
    )

    quantity = st.number_input(
        "Quantity",
        min_value=1,
        value=1,
        step=1
    )

    reason = st.text_area("Reason for Request")

    submitted = st.form_submit_button("Submit Request")


if submitted:

    if not employee_name.strip() or not reason.strip():

        st.warning(
            "Please enter employee name and reason."
        )

    else:

        request_data = {
            "employee_name": employee_name,
            "department": department,
            "asset_type": asset_type,
            "quantity": quantity,
            "reason": reason
        }

        try:

            response = requests.post(
                API_URL,
                json=request_data,
                timeout=30
            )

            response.raise_for_status()

            result = response.json()

            st.success(
                result["message"]
            )

            st.write(
                "Request ID:",
                result["request_id"]
            )

            st.write(
                "Status:",
                result["status"]
            )

        except requests.exceptions.RequestException as error:

            st.error(
                f"Unable to submit request: {error}"
            )