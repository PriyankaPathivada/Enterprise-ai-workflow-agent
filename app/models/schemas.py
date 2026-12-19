from pydantic import BaseModel, Field

from typing import Literal


class ApprovalDecisionRequest(BaseModel):
    request_id: int = Field(gt=0)
    decision: Literal["APPROVED", "REJECTED"]
    comments: str = Field(default="", max_length=1000)
    
class AssetRequest(BaseModel):

    employee_name: str = Field(min_length=1)
    department: str = Field(min_length=1)
    asset_type: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    reason: str = Field(min_length=1)

class AssetResponse(BaseModel):

    request_id: int
    message: str
    employee_name: str
    department: str
    asset_type: str
    quantity: int
    status: str

class AIAgentRequest(BaseModel):
    user_request: str = Field(min_length=1)


class AIAgentResponse(BaseModel):
    user_request: str
    intent: str | None = None
    asset_type: str | None = None
    quantity: int | None = None
    department: str | None = None
    purpose: str | None = None
    inventory_result: dict | None = None
    budget_result: dict | None = None
    validation_error: str | None = None
    ai_response: str