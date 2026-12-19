from app.database.db import get_connection


def is_authorized_approver(user_id: str) -> bool:

    connection = get_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT 1
                FROM authorized_approvers
                WHERE user_id = %s
                  AND is_active = TRUE
            """, (user_id,))

            return cursor.fetchone() is not None

    finally:
        connection.close()