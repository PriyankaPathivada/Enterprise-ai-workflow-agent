import json
import re
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from app.services.foundry_service import get_llm
from app.services.inventory_service import check_inventory
from app.services.budget_service import check_budget


ASSET_MAPPING = {
    "laptop": "Laptop",
    "laptops": "Laptop",
    "monitor": "Monitor",
    "monitors": "Monitor",
    "keyboard": "Keyboard",
    "keyboards": "Keyboard",
    "mouse": "Mouse",
    "mice": "Mouse",
    "headset": "Headset",
    "headsets": "Headset"
}


class AssetAgentState(TypedDict, total=False):
    user_request: str
    intent: str
    asset_type: str | None
    quantity: int | None
    department: str | None
    purpose: str | None
    requested_cost: float | None
    inventory_result: dict
    budget_result: dict
    validation_error: str
    ai_response: str


# Node 1: Understand request using Microsoft Foundry
def understand_request(state: AssetAgentState):

    llm = get_llm()

    prompt = f"""
    You are an enterprise IT asset request assistant.

    Extract the employee's request into JSON.

    Return exactly these keys:

    intent
    asset_type
    quantity
    department
    purpose
    requested_cost

    Allowed intent values:
    - inventory
    - budget
    - full_request

    Intent rules:

    inventory:
    The user only wants to check asset availability.

    budget:
    The user only wants to check whether a department
    can afford a specified amount.

    full_request:
    The user wants to check whether an asset request
    can proceed for approval review.

    Additional rules:
    - Return valid JSON only.
    - Do not include Markdown.
    - Use null for missing values.
    - Do not invent missing information.
    - Quantity must be an integer.
    - requested_cost must be a number when supplied.
    - Do not approve or provision anything.

    Employee request:
    {state["user_request"]}
    """

    response = llm.invoke(prompt)

    content = response.content

    if not isinstance(content, str):
        raise ValueError("Expected a text response from Foundry")

    content = content.strip()

    # Remove Markdown code fences if present
    if content.startswith("```"):
        content = re.sub(
            r"^```(?:json)?\s*",
            "",
            content
        )
        content = re.sub(
            r"\s*```$",
            "",
            content
        )

    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return {
            "validation_error": (
                "Unable to understand the request. "
                "Please provide the asset, quantity, "
                "and department clearly."
            )
        }

    if not isinstance(data, dict):
        return {
            "validation_error": "Invalid request format."
        }

    raw_asset = data.get("asset_type")

    if isinstance(raw_asset, str):
        asset_type = ASSET_MAPPING.get(
            raw_asset.strip().lower(),
            raw_asset.strip()
        )
    else:
        asset_type = None

    return {
        "intent": data.get("intent"),
        "asset_type": asset_type,
        "quantity": data.get("quantity"),
        "department": data.get("department"),
        "purpose": data.get("purpose"),
        "requested_cost": data.get("requested_cost")
    }


# Node 2: Validate extracted information
def validate_request(state: AssetAgentState):

    intent = state.get("intent")

    if intent not in [
        "inventory",
        "budget",
        "full_request"
    ]:
        return {
            "validation_error": "Unable to identify request type."
        }

    if intent in ["inventory", "full_request"]:

        quantity = state.get("quantity")

        if not state.get("asset_type"):
            return {
                "validation_error": "Please specify the IT asset."
            }

        if (
            type(quantity) is not int
            or quantity <= 0
        ):
            return {
                "validation_error": (
                    "Please provide a valid positive quantity."
                )
            }

    if intent in ["budget", "full_request"]:

        if not state.get("department"):
            return {
                "validation_error": "Please specify the department."
            }

    if intent == "budget":

        cost = state.get("requested_cost")

        if (
            type(cost) not in [int, float]
            or not 0 <= cost <= 1_000_000_000
        ):
            return {
                "validation_error": (
                    "Please provide a valid non-negative cost."
                )
            }

    return {
        "validation_error": ""
    }


# Decide whether to continue
def route_after_validation(state: AssetAgentState):

    if state.get("validation_error"):
        return "invalid"

    if state["intent"] == "budget":
        return "budget"

    return "inventory"


# Node 3: Inventory lookup
def inventory_node(state: AssetAgentState):

    result = check_inventory(
        state["asset_type"],
        state["quantity"]
    )

    return {
        "inventory_result": result
    }


# Decide whether budget check is required
def route_after_inventory(state: AssetAgentState):

    if state["intent"] == "inventory":
        return "finish"

    inventory = state["inventory_result"]

    if "total_cost" not in inventory:
        return "finish"

    return "budget"


# Node 4: Budget verification
def budget_node(state: AssetAgentState):

    if state["intent"] == "budget":

        cost = state["requested_cost"]

    else:

        cost = state["inventory_result"]["total_cost"]

    result = check_budget(
        state["department"],
        cost
    )

    return {
        "budget_result": result
    }


# Node 5: Generate final response
def generate_response(state: AssetAgentState):

    if state.get("validation_error"):
        return {
            "ai_response": state["validation_error"]
        }

    intent = state["intent"]

    inventory = state.get("inventory_result")
    budget = state.get("budget_result")

    # Determine eligibility using actual tool results
    eligible = (
        intent == "full_request"
        and isinstance(inventory, dict)
        and isinstance(budget, dict)
        and inventory.get("is_available") is True
        and budget.get("is_sufficient") is True
    )

    prompt = f"""
    You are an enterprise IT asset provisioning assistant.

    Employee request:
    {state["user_request"]}

    Request type:
    {intent}

    Extracted asset:
    {state.get("asset_type")}

    Quantity:
    {state.get("quantity")}

    Department:
    {state.get("department")}

    Inventory result:
    {inventory}

    Budget result:
    {budget}

    Eligibility for approval review:
    {eligible if intent == "full_request" else "Not evaluated"}

    Generate a concise report.

    Rules:
    - Use only the provided tool results.
    - Do not invent inventory or budget information.
    - Clearly identify checks that were not performed.
    - Only describe eligibility when intent is full_request.
    - Eligibility is true only when both checks passed.
    - Do not approve or reject the request.
    - Do not claim assets were provisioned.
    - Do not deduct inventory or budget.
    """

    llm = get_llm()

    response = llm.invoke(prompt)

    return {
        "ai_response": response.content
    }


# Build LangGraph workflow
def create_asset_workflow():

    workflow = StateGraph(AssetAgentState)

    workflow.add_node(
        "understand_request",
        understand_request
    )

    workflow.add_node(
        "validate_request",
        validate_request
    )

    workflow.add_node(
        "inventory_check",
        inventory_node
    )

    workflow.add_node(
        "budget_check",
        budget_node
    )

    workflow.add_node(
        "generate_response",
        generate_response
    )

    workflow.add_edge(
        START,
        "understand_request"
    )

    workflow.add_edge(
        "understand_request",
        "validate_request"
    )

    workflow.add_conditional_edges(
        "validate_request",
        route_after_validation,
        {
            "invalid": "generate_response",
            "inventory": "inventory_check",
            "budget": "budget_check"
        }
    )

    workflow.add_conditional_edges(
        "inventory_check",
        route_after_inventory,
        {
            "finish": "generate_response",
            "budget": "budget_check"
        }
    )

    workflow.add_edge(
        "budget_check",
        "generate_response"
    )

    workflow.add_edge(
        "generate_response",
        END
    )

    return workflow.compile()