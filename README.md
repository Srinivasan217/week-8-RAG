# Business Operations Agent

An AI-powered Business Operations Agent built with Python, FastAPI, SQLite, React, and the NVIDIA AI API.

The application helps users perform business operations such as reviewing sales data, searching company policies, calculating values, drafting emails, and updating customer records. It uses an AI agent workflow with tool execution, security guardrails, audit logging, and human-in-the-loop approval.

## 1. Project Overview

The Business Operations Agent accepts a user's request, uses an AI planner to decide which tool is needed, executes approved operations, and returns a response.

The system is designed with safety and controlled tool access in mind.

## 2. Features

- **AI Agent:** Uses an NVIDIA-hosted language model to understand requests and select tools.
- **Sales Reporting:** Retrieves monthly sales information and regional sales demonstration data.
- **Knowledge Base Search:** Searches company policy information, including employee leave policies.
- **Calculator:** Performs mathematical calculations with safe expression validation.
- **Email Drafting:** Creates mock email drafts without sending emails.
- **CRM Updates:** Updates customer status records.
- **Human-in-the-Loop:** Requires approval for high-risk actions and provides approval and rejection workflows.
- **Security Guardrails:** Checks user input and agent output, detects prompt injection, and protects sensitive information.
- **Long-Term Memory:** Stores and retrieves relevant facts using semantic search.
- **Audit Logging:** Records agent runs, execution steps, and security decisions.
- **Usage Tracking:** Tracks token usage and estimated API costs.
- **Web Dashboard:** Provides an interface for submitting requests, viewing execution progress, and handling approvals.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| AI Model | NVIDIA API |
| Database | SQLite |
| Frontend | React, Vite |
| API Communication | HTTP / REST |
| Testing | pytest |
| Long-Term Memory | Semantic search with embeddings |

## 4. Project Structure

```text
Business-Operations-Agent/
│
├── app/
│   ├── agent.py
│   ├── api.py
│   ├── guards.py
│   ├── risk.py
│   ├── audit.py
│   ├── approval_gate.py
│   ├── long_term_memory.py
│   └── llm_client.py
│
├── tools/
│   └── tool_registry.py
│
├── tests/
│   ├── test_agent.py
│   ├── test_api.py
│   ├── test_approval.py
│   ├── test_approval_gate.py
│   ├── test_guards.py
│   ├── test_long_term_memory.py
│   ├── test_risk.py
│   └── test_tool_registry.py
│
├── memory/
│   └── sales.db
│
├── ui/
│   ├── src/
│   ├── package.json
│   └── ...
│
├── logs/
├── screenshots/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 5. Available Agent Tools

| Tool | Purpose | Risk Level |
|---|---|---|
| `query_sales` | Retrieve monthly sales data | READ |
| `query_sales_by_region` | Retrieve regional sales demonstration data | READ |
| `search_kb` | Search the company knowledge base | READ |
| `calculate` | Perform mathematical calculations | READ |
| `draft_email` | Create a mock email draft | SEND_DELETE |
| `update_crm` | Update customer status | WRITE |

### Regional Sales Demonstration Data

The regional sales tool returns clearly labelled sample demonstration data.

| Region | Sample Sales |
|---|---:|
| Bangalore | ₹150,000 |
| Chennai | ₹190,000 |
| Delhi | ₹160,000 |
| Mumbai | ₹120,000 |
| **Total** | **₹620,000** |

**Important:** These figures are sample demonstration data, not actual company sales.

## 6. Human-in-the-Loop Approval

The application classifies tools according to their risk level.

- **READ:** Executes automatically.
- **WRITE:** Executes according to the configured authorization and notification workflow.
- **SEND_DELETE:** Requires human approval before execution.

Users can approve or reject pending actions through the application.

Email drafting is a mock operation. The application does not send emails.

## 7. Security Features

- Input validation and prompt-injection detection.
- Output security checks.
- Sensitive information masking in audit records.
- Safe mathematical expression evaluation.
- Tool risk classification.
- Human approval for high-risk operations.
- Agent execution and security audit logs.
- Token and iteration limits.

## 8. Installation and Setup

### Prerequisites

- Python 3.12 or a compatible version.
- Node.js and npm.
- NVIDIA API key.

### Step 1: Clone or open the project

Open the project directory in VS Code.

### Step 2: Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Python dependencies

```powershell
pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Add your NVIDIA API key and the other required configuration values.

Do not commit `.env` or expose API keys in screenshots or source code.

### Step 5: Start the backend

From the project root:

```powershell
python -m uvicorn app.api:app --reload --host 127.0.0.1 --port 8000
```

Backend address:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### Step 6: Start the frontend

Open a second terminal:

```powershell
cd ui
npm install
npm run dev -- --host 127.0.0.1
```

Open the local frontend address displayed in the terminal, normally:

`http://127.0.0.1:5173`

## 9. API Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /health` | Check backend health |
| `POST /runs` | Submit an agent request |
| `GET /runs` | Retrieve run history |
| `GET /runs/{id}` | Retrieve a specific run |
| `GET /pending-actions` | View pending approval actions |
| `POST /approvals/{action_id}/approve` | Approve a pending action |
| `POST /approvals/{action_id}/reject` | Reject a pending action |
| `GET /usage` | View usage information |

## 10. Running Tests

Activate the virtual environment and run:

```powershell
python -m pytest -v
```

The current verified test result during development is:

**76 tests passed.**

## 11. Demo Scenarios

The following scenarios can be demonstrated through the dashboard:

1. **Sales Snapshot:** Generate a regional sales summary using sample demonstration data.
2. **Employee Leave:** Search the company knowledge base for leave policies.
3. **Customer Update:** Request a CRM status update and demonstrate the approval workflow.
4. **Email Draft:** Generate a mock email draft without sending it.
5. **Security:** Demonstrate how unsafe or prompt-injection requests are handled.

## 12. Important Notes

- Keep API keys and encryption secrets private.
- Do not commit `.env` files.
- Regional sales figures are sample demonstration data.
- Email drafting does not send emails.
- Database records and audit logs should be handled securely.
- API costs depend on the configured provider pricing and usage rates.

## 13. Project Status

The project currently has a verified automated test result of 76 passing tests.

The final end-to-end dashboard demonstration and submission review should also be completed before final delivery.

---

**Project:** Business Operations Agent  
**Purpose:** AI-assisted business operations with controlled tool execution, security, and human approval.