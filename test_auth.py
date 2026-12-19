from getpass import getpass

from app.services.auth_service import login_user


def main():

    email = input("Enter email: ").strip()
    password = getpass("Enter password: ")

    try:
        result = login_user(email, password)

        print("Login successful")
        print("User ID:", result["user_id"])
        print("Email:", result["email"])

    except Exception as error:
        print("Login failed:", str(error))


if __name__ == "__main__":
    main()