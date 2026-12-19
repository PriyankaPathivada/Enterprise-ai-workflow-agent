from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from langgraph.checkpoint.memory import InMemorySaver

from app.services.approval_service import process_approval


class ApprovalState(TypedDict, total=False):
    request_id: int
    approver_id: str
    decision: str
    comments: str
    approval_result: dict


# Node 1: Pause for human approval
def human_approval_node(state: ApprovalState):

    decision_data = interrupt({
        "message": "Human approval required",
        "request_id": state["request_id"]
    })

    if not isinstance(decision_data, dict):
        raise ValueError("Approval decision must be a dictionary")

    return {
        "approver_id": decision_data["approver_id"],
        "decision": decision_data["decision"],
        "comments": decision_data.get("comments", "")
    }


# Node 2: Process the human decision
def process_decision_node(state: ApprovalState):

    result = process_approval(
        request_id=state["request_id"],
        approver_id=state["approver_id"],
        decision=state["decision"],
        comments=state.get("comments", "")
    )

    return {
        "approval_result": result
    }


# Build approval workflow
def create_approval_workflow():

    workflow = StateGraph(ApprovalState)

    workflow.add_node(
        "human_approval",
        human_approval_node
    )

    workflow.add_node(
        "process_decision",
        process_decision_node
    )

    workflow.add_edge(
        START,
        "human_approval"
    )

    workflow.add_edge(
        "human_approval",
        "process_decision"
    )

    workflow.add_edge(
        "process_decision",
        END
    )

    checkpointer = InMemorySaver()

    return workflow.compile(
        checkpointer=checkpointer
    )