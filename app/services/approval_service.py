from app.database.db import get_connection


class ApprovalError(Exception):
    pass


def process_approval(
    request_id: int,
    approver_id: str,
    decision: str,
    comments: str = ""
):

    if type(request_id) is not int or request_id <= 0:
        raise ApprovalError("Invalid request ID")

    if not approver_id or not approver_id.strip():
        raise ApprovalError("Approver ID is required")

    approver_id = approver_id.strip()

    decision = decision.strip().upper()

    if decision not in ["APPROVED", "REJECTED"]:
        raise ApprovalError(
            "Decision must be APPROVED or REJECTED"
        )

    connection = get_connection()

    try:
        with connection:
            with connection.cursor() as cursor:

                # Lock the request during the transaction
                cursor.execute("""
                    SELECT status, ai_eligible, approver_id
                    FROM asset_requests
                    WHERE id = %s
                    FOR UPDATE
                """, (request_id,))

                request = cursor.fetchone()

                if request is None:
                    raise ApprovalError(
                        "Asset request not found"
                    )

                current_status, ai_eligible, assigned_approver = request

                if current_status != "PENDING_APPROVAL":
                    raise ApprovalError(
                        "Request is not pending approval"
                    )

                if assigned_approver != approver_id:
                    raise ApprovalError(
                        "Approver is not assigned to this request"
                    )

                if decision == "APPROVED" and ai_eligible is not True:
                    raise ApprovalError(
                        "Request is not eligible for approval"
                    )

                # Update request status
                cursor.execute("""
                    UPDATE asset_requests
                    SET status = %s
                    WHERE id = %s
                """, (
                    decision,
                    request_id
                ))

                # Save human decision in audit history
                cursor.execute("""
                    INSERT INTO approval_history (
                        request_id,
                        approver_id,
                        decision,
                        comments
                    )
                    VALUES (%s, %s, %s, %s)
                    RETURNING id
                """, (
                    request_id,
                    approver_id,
                    decision,
                    comments
                ))

                history_id = cursor.fetchone()[0]

        return {
            "request_id": request_id,
            "approval_id": history_id,
            "approver_id": approver_id,
            "decision": decision,
            "status": decision,
            "message": "Approval decision recorded successfully"
        }

    finally:
        connection.close()