# Enterprise AI Workflow Automation Agent

An AI-powered IT asset provisioning and approval workflow
built using Python, FastAPI, LangGraph, Microsoft Foundry,
PostgreSQL, Supabase Auth, and Streamlit.

## Overview

This project demonstrates an enterprise-style AI agent that
interprets natural-language IT asset requests, checks inventory
and departmental budgets, and supports human approval workflows.

The application separates AI recommendations from authorized
human decisions.

## Features

- IT asset request submission
- PostgreSQL request persistence
- AI-powered request understanding
- Inventory availability checks
- Department budget verification
- LangGraph workflow orchestration
- AI-driven tool selection
- Human approval and rejection
- Approval audit history
- Supabase authentication
- Protected FastAPI approval endpoint
- Streamlit employee and approval dashboards

## Live Demo

**Application:** https://enterprise-ai-workflow-agent-e3zdddmfnm8elgfmqssv8s.streamlit.app/

**Source Code:** https://github.com/PriyankaPathivada/Enterprise-ai-workflow-agent

### Demo Instructions

1. Open the Streamlit application.
2. Sign in using an authorized demonstration account.
3. View assigned pending IT asset requests.
4. Review the requested assets, quantity, and estimated cost.
5. Approve or reject a synthetic request.
6. Verify that the decision is recorded in the audit history.

Note: The approval dashboard requires authentication.
Public visitors cannot approve requests without authorization.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Backend | FastAPI |
| Frontend | Streamlit |
| AI Model | Microsoft Foundry (gpt-4.1-mini) |
| Orchestration | LangGraph |
| Database | PostgreSQL |
| Authentication | Supabase Auth |
| Validation | Pydantic |
| Package Management | uv |

## Architecture

1. Employee submits an IT asset request through Streamlit.
2. FastAPI validates and stores the request in PostgreSQL.
3. LangGraph interprets natural-language requests.
4. Inventory and budget tools query PostgreSQL.
5. The AI generates an eligibility assessment.
6. Eligible requests can be prepared for human review.
7. Authenticated approvers submit decisions through FastAPI.
8. PostgreSQL records approval decisions and audit history.

## Project Structure

- `app/main.py`: FastAPI endpoints
- `app/database/`: PostgreSQL integration
- `app/services/`: Business logic and authentication
- `app/workflows/`: LangGraph workflows
- `app/models/`: Pydantic request schemas
- `app/dashboard/`: Streamlit interfaces

## Local Setup

### 1. Clone the repository

git clone https://github.com/PriyankaPathivada/Enterprise-ai-workflow-agent.git

### 2. Install dependencies

uv sync

### 3. Configure environment variables

Copy `.env.example` to `.env` and configure your credentials.

### 4. Configure PostgreSQL

Create a database named `enterprise_workflow_db`.

Initialize the required tables using the database functions
and approval schema setup instructions.

### 5. Start FastAPI

uv run uvicorn app.main:app --reload

### 6. Start Employee Dashboard

uv run streamlit run app/dashboard/streamlit_app.py

### 7. Start Approval Dashboard

PYTHONPATH=. uv run streamlit run app/dashboard/approval_dashboard.py

## Example Use Case

Employee request:

"Can Engineering provision 2 laptops for onboarding?"

The AI checks:

- Available laptop inventory
- Estimated asset cost
- Engineering department budget
- Eligibility for approval review

A human reviewer must approve or reject the request.

## Security

- Supabase Auth verifies reviewer identities.
- FastAPI validates access tokens.
- Authorized approvers are maintained in PostgreSQL.
- Approval decisions require matching assigned approver IDs.
- PostgreSQL transactions protect decision updates.
- Audit history records approval decisions.
- The AI cannot independently approve requests.

## Current Limitations

- AI eligibility assessment and request submission are not yet
  fully connected into one automatic workflow.
- The approval workflow uses an in-memory LangGraph checkpointer
  in its local demonstration.
- Approval does not automatically provision assets.
- Inventory and budget balances are not deducted on approval.
- Cloud deployment requires hosted PostgreSQL and production
  security verification.

## Future Improvements

- Persistent LangGraph checkpoints
- Automatic request-to-approval routing
- Inventory reservation and provisioning transactions
- Automated security testing
- Monitoring and observability
- Role-based employee and reviewer dashboards

## Author

Priyanka Pathivada
