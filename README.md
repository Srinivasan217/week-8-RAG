# Business Operations AI Agent

An autonomous Business Operations AI Agent built with **FastAPI**, **React**, and **NVIDIA LLM planning**, featuring risk-based tool execution, human-in-the-loop approval workflows, token/iteration guardrails, and a live audit dashboard.

---

## Key Features

- **Multi-Tool Business Operations:**
  - `query_sales_by_region`: Generates regional sales reports across all four regions (totaling ₹620,000 in sample demonstration data).
  - `search_kb`: Searches internal company knowledge base policies (e.g., employee leave policy).
  - CRM & operational tools with structured argument validation.
- **Governance & Safety Guardrails:**
  - **Risk Classification:** Distinguishes low-risk `READ` actions from sensitive `WRITE` actions.
  - **Human-in-the-Loop Approval Gate:** Pauses high-risk operations (`paused_for_approval`) until a reviewer approves or rejects the action in the UI.
  - **Input & Output Security Checks:** Guards against unsafe prompts and outputs.
  - **Resource Controls:** Enforces maximum iteration limits (`MAX_ITERATIONS = 15`) and token budgets (`TOKEN_BUDGET = 5000`).
- **Live Operations Dashboard & Audit Trail:**
  - Real-time step-by-step execution trace, token usage tracking, approval cards, and persistent run history.

---

## Project Structure

```text
Business-Operations-Agent/
├── app/
│   ├── agent.py              # Core planner loop, budget & iteration enforcement
│   ├── api.py                # FastAPI endpoints (/runs, /approvals, /health)
│   ├── approval_gate.py      # Risk classification & human approval gate
│   ├── audit.py              # Execution audit logging
│   ├── llm_client.py         # NVIDIA LLM client with token usage tracking
│   └── long_term_memory.py   # Persistent memory storage
├── tools/
│   └── tool_registry.py      # Tool schemas & implementations
├── ui/
│   └── src/                  # React + Vite dashboard application
└── tests/                    # Automated pytest suite (76 tests)
```

---

## Setup & Running Locally

### 1. Prerequisites
- Python 3.10+
- Node.js 18+

### 2. Backend Setup
```bash
pip install -r requirements.txt
```

Set your environment variables (e.g., in `.env` or your shell):
```bash
NVIDIA_API_KEY=your_api_key_here
NVIDIA_INPUT_COST_PER_MILLION=0
NVIDIA_OUTPUT_COST_PER_MILLION=0
```

Start the FastAPI server from the project root:
```bash
uvicorn app.api:app --reload
```

### 3. Frontend Setup
Open a second terminal, navigate to `ui/`, install dependencies, and start Vite:
```bash
cd ui
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Running Tests

Run the automated test suite (76 tests covering tool registration, risk classification, long-term memory, and agent workflows):

```bash
pytest
```

---

## Sample Demonstration Note

Regional sales figures returned by `query_sales_by_region` (totaling **₹620,000** across four regions) are **sample demonstration data** used to validate reporting and tool-selection workflows.
