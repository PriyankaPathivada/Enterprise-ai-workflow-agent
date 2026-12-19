import os

from dotenv import load_dotenv
from supabase import create_client

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv()


def get_supabase_client():

    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_PUBLISHABLE_KEY")

    if not url or not key:
        raise ValueError(
            "Supabase URL or publishable key is missing"
        )

    return create_client(url, key)


def login_user(email: str, password: str):

    client = get_supabase_client()

    response = client.auth.sign_in_with_password({
        "email": email,
        "password": password
    })

    if response.session is None:
        raise ValueError("Authentication failed")

    return {
        "access_token": response.session.access_token,
        "user_id": response.user.id,
        "email": response.user.email
    }

def verify_access_token(access_token: str):

    if not access_token:
        raise ValueError("Access token is required")

    client = get_supabase_client()

    response = client.auth.get_user(access_token)

    if response.user is None:
        raise ValueError("Invalid authentication token")

    return {
        "user_id": response.user.id,
        "email": response.user.email
    }