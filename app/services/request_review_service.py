from decimal import Decimal

from app.database.db import get_connection


class ReviewError(Exception):
    pass


def prepare_request_for_approval(
    request_id: int,
    approver_id: str
):
    if type(request_id) is not int or request_id <= 0:
        raise ReviewError("Invalid request ID")

    if not approver_id or not approver_id.strip():
        raise ReviewError("Approver ID is required")

    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:

                # Lock the asset request
                cursor.execute("""
                    SELECT
                        department,
                        asset_type,
                        quantity,
                        status
                    FROM asset_requests
                    WHERE id = %s
                    FOR UPDATE
                """, (request_id,))

                request = cursor.fetchone()

                if request is None:
                    raise ReviewError(
                        "Asset request not found"
                    )

                department, asset_type, quantity, status = request

                if status != "RECEIVED":
                    raise ReviewError(
                        "Only RECEIVED requests can enter review"
                    )

                # Check inventory
                cursor.execute("""
                    SELECT available_quantity, unit_price
                    FROM asset_inventory
                    WHERE LOWER(asset_type) = LOWER(%s)
                    FOR UPDATE
                """, (asset_type,))

                inventory = cursor.fetchone()

                if inventory is None:
                    raise ReviewError("Asset not found")

                available_quantity, unit_price = inventory

                if available_quantity < quantity:
                    raise ReviewError(
                        "Insufficient inventory"
                    )

                estimated_cost = (
                    Decimal(unit_price) * quantity
                )

                # Check department budget
                cursor.execute("""
                    SELECT available_budget
                    FROM department_budgets
                    WHERE LOWER(department) = LOWER(%s)
                    FOR UPDATE
                """, (department,))

                budget = cursor.fetchone()

                if budget is None:
                    raise ReviewError(
                        "Department budget not found"
                    )

                available_budget = budget[0]

                if available_budget < estimated_cost:
                    raise ReviewError(
                        "Insufficient department budget"
                    )

                # Move request to human approval review
                cursor.execute("""
                    UPDATE asset_requests
                    SET
                        status = 'PENDING_APPROVAL',
                        estimated_cost = %s,
                        ai_eligible = TRUE,
                        approver_id = %s
                    WHERE id = %s
                """, (
                    estimated_cost,
                    approver_id.strip(),
                    request_id
                ))

        return {
            "request_id": request_id,
            "status": "PENDING_APPROVAL",
            "estimated_cost": float(estimated_cost),
            "ai_eligible": True,
            "approver_id": approver_id.strip(),
            "message": "Request is ready for human approval"
        }

    finally:
        connection.close()