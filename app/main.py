from fastapi import FastAPI,HTTPException, Query,Depends, Header
from app.models.schemas import AssetRequest, AssetResponse, ApprovalDecisionRequest
from app.database.db import create_table, save_asset_request, get_pending_requests
from app.services.inventory_service import check_inventory
from app.services.budget_service import check_budget
import logging
from app.services.auth_service import verify_access_token
from app.services.authorization_service import is_authorized_approver
from app.services.approval_service import (
    process_approval,
    ApprovalError
)
from fastapi import HTTPException

from app.models.schemas import AIAgentRequest, AIAgentResponse
from app.workflows.asset_workflow import create_asset_workflow
app = FastAPI(
    title="Enterprise AI Workflow Automation Agent"
)


@app.get("/")
def home():

    return {
        "message": "Enterprise AI Workflow Agent API is running"
    }

@app.get("/inventory/{asset_type}")
def get_inventory(
    asset_type: str,
    quantity: int = Query(default=1, gt=0)
):

    result = check_inventory(asset_type, quantity)

    if "message" in result:
        raise HTTPException(
            status_code=404,
            detail=result["message"]
        )

    return result

@app.post("/asset-request", response_model=AssetResponse)
def create_asset_request(request: AssetRequest):

    # Ensure the table exists
    create_table()

    # Save request to PostgreSQL
    request_id = save_asset_request(request)

    return AssetResponse(
        request_id=request_id,
        message="Asset request received successfully",
        employee_name=request.employee_name,
        department=request.department,
        asset_type=request.asset_type,
        quantity=request.quantity,
        status="RECEIVED"
    )

@app.get("/budget/{department}")
def get_budget(
    department: str,
    requested_cost: float = Query(..., ge=0)
):

    result = check_budget(department, requested_cost)

    if "message" in result:
        raise HTTPException(
            status_code=404,
            detail=result["message"]
        )

    return result

logger = logging.getLogger(__name__)

asset_graph = create_asset_workflow()


@app.post("/ai/asset-check", response_model=AIAgentResponse)
def ai_asset_check(request: AIAgentRequest):

    if not request.user_request.strip():
        raise HTTPException(
            status_code=400,
            detail="User request cannot be empty."
        )

    try:
        result = asset_graph.invoke({
            "user_request": request.user_request
        })

        return AIAgentResponse(
            user_request=request.user_request,
            intent=result.get("intent"),
            asset_type=result.get("asset_type"),
            quantity=result.get("quantity"),
            department=result.get("department"),
            purpose=result.get("purpose"),
            inventory_result=result.get("inventory_result"),
            budget_result=result.get("budget_result"),
            validation_error=result.get("validation_error"),
            ai_response=result.get(
                "ai_response",
                "No AI response generated."
            )
        )

    except Exception:
        logger.exception("AI asset investigation failed")

        raise HTTPException(
            status_code=500,
            detail="AI asset check failed. Check backend logs."
        )


def get_current_user(
    authorization: str | None = Header(default=None)
):

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Authentication token is required"
        )

    access_token = authorization.split(" ", 1)[1].strip()

    if not access_token:
        raise HTTPException(
            status_code=401,
            detail="Authentication token is required"
        )

    try:
        return verify_access_token(access_token)

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token"
        )


@app.post("/approval/decision")
def submit_approval_decision(
    request: ApprovalDecisionRequest,
    current_user: dict = Depends(get_current_user)
):

    user_id = current_user["user_id"]

    try:
        if not is_authorized_approver(user_id):
            raise HTTPException(
                status_code=403,
                detail="User is not authorized to approve requests"
            )

        result = process_approval(
            request_id=request.request_id,
            approver_id=user_id,
            decision=request.decision,
            comments=request.comments
        )

        return result

    except ApprovalError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

@app.get("/approval/pending")
def get_approval_pending(
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["user_id"]

    if not is_authorized_approver(user_id):
        raise HTTPException(
            status_code=403,
            detail="User is not an authorized approver"
        )

    requests = get_pending_requests()

    return [
        {
            **request,
            "estimated_cost": (
                float(request["estimated_cost"])
                if request["estimated_cost"] is not None
                else None
            )
        }
        for request in requests
        if request["approver_id"] == user_id
    ]