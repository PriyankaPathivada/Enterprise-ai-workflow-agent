from getpass import getpass

import requests

from app.services.auth_service import login_user


API_URL = "https://enterprise-ai-workflow-agent.onrender.com/approval/decision"


def main():
    email = input("Supabase email: ").strip()
    password = getpass("Supabase password: ")

    auth = login_user(email, password)
    token = auth["access_token"]

    request_id = int(input("Request ID: "))
    decision = input("Decision (APPROVED/REJECTED): ").strip().upper()

    response = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {token}"
        },
        json={
            "request_id": request_id,
            "decision": decision,
            "comments": "Authenticated API test"
        },
        timeout=30
    )

    print("HTTP status:", response.status_code)
    print("Response:", response.json())


if __name__ == "__main__":
    main()