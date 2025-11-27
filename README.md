# End-to-End Fault-Tolerant GenAI Agent System

This repository implements a complete End-to-End system demonstrating:

✔️ Local API Engineering  
✔️ LLM Agent Tool-Orchestration  
✔️ Fault-Tolerant Business Logic Handling  
✔️ GitHub Actions CI/CD Automation  
✔️ Azure Terraform Infrastructure  
✔️ Optional API Authentication  

Each part is fully functional and designed to simulate a real-world production environment, while remaining minimal enough to be easy to test locally.

---

# 🗂️ Repository Structure

```
End-to-End-Fault-Tolerant-GenAI-Agent-System/
│
├── backend/
│   ├── main.py                 # Mock Ticketing API
│   └── requirements.txt
│
├── agent.py                    # GenAI agent (REST-based Azure OpenAI)
├── pr_review.py                # PR review bot script
│
├── .github/
│   └── workflows/
│       └── pr_review.yml       # GitHub Actions automation
│
├── infra/
│   ├── main.tf                 # Terraform Azure infra skeleton
│   ├── variables.tf
│   └── outputs.tf
│
└── README.md (this file)
```

---

# 🧩 PART 1 — Mock Ticketing API (FastAPI)

A minimal, self-contained HTTP API simulating a ticket management backend.

## 🎯 Purpose

The Mock Ticket API mimics a small helpdesk/ticketing backend. It is intentionally simple but includes essential real-world features:

* CRUD operations (Create, Retrieve, Update, Delete)
* Input validation using pydantic
* Business logic constraints
* Proper HTTP error codes (404, 422)
* In-memory storage
* Auto-updated timestamps
* Optional comments and resolution fields

This forms the “tool” that the GenAI agent will interact with in Part 2.

## ✨ Features

Each ticket contains:

| Field         | Description                                   |
| ------------- | --------------------------------------------- |
| `id`          | Auto-increment integer                        |
| `title`       | Required string                               |
| `description` | Required string                               |
| `status`      | One of: `OPEN`, `RESOLVED`, `CLOSED`          |
| `resolution`  | Optional note (required if status = RESOLVED) |
| `comments`    | Optional                                      |
| `created`     | Timestamp                                     |
| `updated`     | Timestamp                                     |

## 🔧 Business Logic Rules

The API enforces rules and returns structured errors:

### 1️⃣ Invalid ID → 404

If you GET / PUT / DELETE a non-existent ticket:

```json
HTTP 404 Not Found
{
  "detail": "Ticket with id X not found"
}
```

### 2️⃣ Invalid Status → 422

Only these values are allowed: `OPEN`, `RESOLVED`, `CLOSED`.

Invalid: `"PROGRESS"` returns:

```json
HTTP 422 Unprocessable Entity
{
  "detail": "Invalid status. Valid: OPEN, RESOLVED, CLOSED"
}
```

### 3️⃣ RESOLVED requires a resolution

If a user sets `status = "RESOLVED"` but provides no resolution, the API returns a 422 error.

## 🚀 Running the API

### Step 1 — Activate environment

```bash
conda activate genai_api
```

### Step 2 — Install dependencies

```bash
cd backend
pip install -r requirements.txt
```

### Step 3 — Run the server

```bash
uvicorn main:app --reload
```

### Step 4 — Explore API via Swagger UI

FastAPI automatically generates OpenAPI docs at `http://127.0.0.1:8000/docs`.

---

# 🤖 PART 2 — GenAI Agent (Client)

A locally running LLM-powered agent that interprets natural language requests and transforms them into API operations.

## 🎯 Goal

The agent allows users to *talk* to the ticketing system using normal sentences.

**Example:**
> **User:** “Create a new ticket about a keyboard not working.”  
> **Agent:** Calls Azure OpenAI → Extracts structure → Calls POST /tickets → Returns success.

## 🧠 Agent Architecture

```
User Input →
    LLM (Azure OpenAI) →
        Structured Plan (JSON: {action, parameters}) →
            TicketingAPIClient (HTTP calls) →
                Mock API →
                    Response or Business Logic Error →
                        Agent interprets →
                            Human-friendly reply
```

The agent can:
✔ Create tickets  
✔ List tickets (optionally filtered)  
✔ Retrieve a ticket by ID  
✔ Update a ticket  
✔ Delete a ticket  
✔ Handle errors through reasoning  
✔ Prompt the user with helpful explanations  

## 🌩️ Using Azure OpenAI (REST API)

To avoid dependency issues, the agent uses **raw HTTPS requests** to the Azure OpenAI endpoint.

### Required Env Vars:

```
AZURE_OPENAI_ENDPOINT
AZURE_OPENAI_API_KEY
AZURE_OPENAI_API_VERSION
AZURE_OPENAI_DEPLOYMENT
```

## ▶️ Running the Agent

**Important:** Keep the FastAPI server running in another terminal.

### 1️⃣ Set Azure environment variables

```bash
set AZURE_OPENAI_ENDPOINT=https://candidate-take-home.openai.azure.com/
set AZURE_OPENAI_API_KEY=YOUR_KEY
set AZURE_OPENAI_API_VERSION=2024-12-01-preview
set AZURE_OPENAI_DEPLOYMENT=gpt-4o-mini
```

### 2️⃣ Run agent

```bash
python agent.py
```

### 3️⃣ Example interactions

```
You: Create a new ticket about a keyboard not working.
Agent: Created ticket 1 with status OPEN.

You: Retrieve all open tickets.
Agent:
- #1 Keyboard not working (status: OPEN)

You: Update ticket 1 to PROGRESS.
Agent: PROGRESS is not a valid status. Valid: OPEN, RESOLVED, CLOSED.

You: Update ticket 1 to RESOLVED with resolution "Replaced cable".
Agent: Updated ticket #1. Status: RESOLVED.
```

## 🧪 Error Handling

The agent interprets errors:
*   **404**: “The ticket does not exist…”
*   **422**: Explains valid statuses, or missing resolution
*   **Network errors**: Graceful fallback
*   **Parsing errors**: Returns a safe “unknown action”

---

# 🛠️ PART 3 — PR Review Bot (GitHub Actions)

A minimal but functional CI system that triggers an LLM-based code review when a Pull Request is opened or updated.

## 🎯 Purpose

This demonstrates:
*   GitHub Actions YAML workflows
*   Running scripts on PR events
*   Reading PR metadata
*   Calling Azure OpenAI to analyze diffs
*   Posting review comments back to Pull Requests

## 🧱 Workflow Overview

```
Developer opens PR →
    GitHub Actions triggers →
        Checkout code →
        Extract PR diff →
        Run pr_review.py →
            Send diff to LLM →
            Get suggestions →
        Action posts review comment back to PR
```

## 📁 Files

*   `.github/workflows/pr_review.yml`
*   `pr_review.py`

## ▶️ Workflow Logic

The workflow triggers on `pull_request` (opened, synchronize). It checks out the repo, installs Python, runs the review script, and posts the comment using the GitHub API.

## ▶️ Running Locally (for testing diff → LLM)

```bash
python pr_review.py
```

---

# 🏗️ PART 4 — Terraform Azure Infrastructure Skeleton

A minimal but valid Terraform configuration describing how the FastAPI backend *would* be deployed in Azure.

**Important:** This is a configuration demonstration. Deployment is not required.

## 🎯 Goal

Show familiarity with:
*   Resource groups
*   Azure App Services
*   Variables & Outputs
*   Terraform structure (`init`, `validate`)

## 📂 Folder Structure

```
infra/
   main.tf
   variables.tf
   outputs.tf
```

## 📦 Resources

*   **azurerm_resource_group**: Container for Azure services.
*   **azurerm_app_service_plan**: Defines compute capacity.
*   **azurerm_linux_web_app**: Represents the FastAPI app hosting.

## 📤 Variables & Outputs

*   **Variables**: `resource_group_name`, `location`
*   **Outputs**: URL of the deployed web app, Resource group name

## ▶️ Validating Terraform

### Step 1 — Ensure Terraform is available

```bash
conda activate genai_api
terraform -v
```

### Step 2 — Initialize

```bash
cd infra
terraform init
```

### Step 3 — Validate

```bash
terraform validate
```

Expected output: `Success! The configuration is valid.`

---

# 🔐 BONUS — Simple API Authentication

The system supports optional header-based API key protection.

### Step 1 — Environment variable

```bash
set TICKET_API_KEY=supersecret123
```

### Step 2 — Add FastAPI dependency

```python
from fastapi.security import APIKeyHeader
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
```

### Step 3 — Apply to endpoints

```python
@app.get("/tickets", dependencies=[Depends(get_api_key)])
```

### Step 4 — Agent includes header

```python
HEADERS = {"X-API-Key": os.environ["TICKET_API_KEY"]}
```

---

# 🟢 HOW TO RUN EVERYTHING (FULL SYSTEM)

## 1️⃣ Start the Mock API

```bash
conda activate genai_api
cd backend
uvicorn main:app --reload
```

## 2️⃣ Start the Agent

```bash
conda activate genai_api
set AZURE_OPENAI_* variables
python agent.py
```

## 3️⃣ Test Terraform

```bash
conda activate genai_api
cd infra
terraform init
terraform validate
```

## 4️⃣ Test GitHub PR Review

Push a branch → open a PR → GitHub Actions runs automatically.
