from langgraph.types import Command

from app.workflows.approval_workflow import create_approval_workflow


# Replace with your actual PostgreSQL request ID
REQUEST_ID = 5


def main():

    graph = create_approval_workflow()

    config = {
        "configurable": {
            "thread_id": f"approval-{REQUEST_ID}"
        }
    }

    # Step 1: Start workflow
    result = graph.invoke(
        {"request_id": REQUEST_ID},
        config=config
    )

    print("Workflow paused:")
    print(result)

    # Step 2: Resume with human decision
    result = graph.invoke(
        Command(
            resume={
                "approver_id": "demo-approver-001",
                "decision": "APPROVED",
                "comments": "Approved for onboarding"
            }
        ),
        config=config
    )

    print("\nFinal approval result:")
    print(result["approval_result"])


if __name__ == "__main__":
    main()