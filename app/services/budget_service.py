from app.database.db import get_connection


def check_budget(department, requested_cost):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT available_budget
        FROM department_budgets
        WHERE LOWER(department) = LOWER(%s)
    """, (department,))

    result = cursor.fetchone()

    cursor.close()
    connection.close()

    if result is None:
        return {
            "department": department,
            "message": "Department not found"
        }

    available_budget = result[0]

    return {
        "department": department,
        "available_budget": float(available_budget),
        "requested_cost": float(requested_cost),
        "is_sufficient": available_budget >= requested_cost
    }