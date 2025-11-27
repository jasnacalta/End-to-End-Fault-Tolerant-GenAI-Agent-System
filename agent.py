import os
import json
from dataclasses import dataclass
from typing import Any, Dict, Optional

import requests


MOCK_API_BASE_URL = "http://127.0.0.1:8000"  # Tells the agent where the Mock API is running


# ============================
#       Define errors
# ============================

@dataclass
class BusinessLogicError(Exception):
    """
    Custom exception for 4xx errors from the Mock API.
    Contains:
    - status_code (e.g., 404, 422)
    - detail (message returned by the API)
    """
    status_code: int
    detail: str

    def __str__(self) -> str:
        return f"HTTP {self.status_code}: {self.detail}"


# ============================
# Client for the Mock Ticketing API
# ============================

class TicketingAPIClient:
    """
    HTTP client for the Mock Ticketing API.
    Maps Python methods to REST endpoints:
    - create_ticket  -> POST /tickets
    - list_tickets   -> GET  /tickets
    - get_ticket     -> GET  /tickets/{id}
    - update_ticket  -> PUT  /tickets/{id}
    - delete_ticket  -> DELETE /tickets/{id}
    """

    def __init__(self, base_url: str = MOCK_API_BASE_URL):
        self.base_url = base_url.rstrip("/")

    def _handle_response(self, response: requests.Response) -> Any:
        """
        Handles the response:
        - If 4xx: raises BusinessLogicError with 'detail' for client errors
        - If 5xx: raises for status_code for server errors
        - If 204: returns None
        - Otherwise: returns JSON (or raw text if not JSON)
        """
        if 400 <= response.status_code < 500: # handle mistakes made by the user
            try:
                data = response.json()
                detail = data.get("detail", response.text)
            except ValueError:
                detail = response.text

            raise BusinessLogicError(response.status_code, detail)

        response.raise_for_status() # handle server errors (5xx)

        if response.status_code == 204: # No Content
            return None

        try:            # handle successful responses
            return response.json()
        except ValueError:
            return response.text

    def create_ticket(
        self,
        title: str,
        description: str,
        status: str = "OPEN",
        resolution: Optional[str] = None,
        comments: Optional[str] = None,
    ) -> Dict[str, Any]:
        # Create a new ticket.
        # In 1.1 Core Functionality, ambiguous instructions
        # are given about the fields "status" and "resolution".
        # Looks like the two have been switched, as
        # resolution is further down treated as a comment, and not
        # as a status.
        # Therefore, I have used status (OPEN, RESOLVED, CLOSED)
        # and resolution as the comment to the resolved status on the ticket.
        payload = {
            "title": title,
            "description": description,
            "status": status,
            "resolution": resolution,
            "comments": comments,
        }
        response = requests.post(f"{self.base_url}/tickets", json=payload)
        return self._handle_response(response)

    def list_tickets(self, status: Optional[str] = None):
        params = {}
        if status is not None:
            params["status"] = status
        response = requests.get(f"{self.base_url}/tickets", params=params)
        return self._handle_response(response)

    def get_ticket(self, ticket_id: int):
        response = requests.get(f"{self.base_url}/tickets/{ticket_id}")
        return self._handle_response(response)

    def update_ticket(
        self,
        ticket_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[str] = None,
        resolution: Optional[str] = None,
        comments: Optional[str] = None,
    ):
        payload: Dict[str, Any] = {}
        if title is not None:
            payload["title"] = title
        if description is not None:
            payload["description"] = description
        if status is not None:
            payload["status"] = status
        if resolution is not None:
            payload["resolution"] = resolution
        if comments is not None:
            payload["comments"] = comments

        response = requests.put(f"{self.base_url}/tickets/{ticket_id}", json=payload)
        return self._handle_response(response)

    def delete_ticket(self, ticket_id: int):
        response = requests.delete(f"{self.base_url}/tickets/{ticket_id}")
        return self._handle_response(response)


# ============================
# FUNCTION TO CALL AZURE OPENAI (via REST, WITHOUT the openai library)
# ============================

def call_llm_to_plan_action(user_input: str) -> Dict[str, Any]:
    """
    Directly uses the Azure OpenAI REST API (Chat Completions)
    to transform the user's text into a structured plan:
    {
      "action": "...", # for example, "create_ticket"
      "parameters": {...} # parameters for the action
        }
    """

    endpoint = os.environ.get("AZURE_OPENAI_ENDPOINT")
    api_key = os.environ.get("AZURE_OPENAI_API_KEY")
    api_version = os.environ.get("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
    deployment = os.environ.get("AZURE_OPENAI_DEPLOYMENT", "gpt-4o-mini")

    if not endpoint or not api_key:
        # Don't crash: return an "unknown action"
        return {
            "action": "unknown",
            "parameters": {
                "error": "Azure OpenAI not configured. "
                         "Please set AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY."
            },
        }

    # REST URL for the Chat Completions API:
    # https://{endpoint}/openai/deployments/{deployment}/chat/completions?api-version=...
    url = endpoint.rstrip("/") + f"/openai/deployments/{deployment}/chat/completions"
    params = {"api-version": api_version}

    system_prompt = """
You are a helpful support ticket assistant agent.
Your job is to read the user's message and decide which ticket operation to perform.

You MUST respond with a pure JSON object, no extra text, with this structure:

{
  "action": "<one of: create_ticket, list_tickets, get_ticket, update_ticket, delete_ticket, exit>",
  "parameters": {
    ...
  }
}

Actions and parameters:

- create_ticket:
  - title (string)
  - description (string)
  - status (string, optional, default "OPEN")
  - resolution (string, optional)
  - comments (string, optional)

- list_tickets:
  - status (string, optional, one of: "OPEN", "RESOLVED", "CLOSED")

- get_ticket:
  - id (integer)

- update_ticket:
  - id (integer)
  - title (string, optional)
  - description (string, optional)
  - status (string, optional, e.g. "OPEN", "RESOLVED", "CLOSED")
  - resolution (string, optional)
  - comments (string, optional)

- delete_ticket:
  - id (integer)

- exit:
  - no parameters

Examples of mapping:

User: "Create a new ticket about a keyboard not working."
JSON:
{
  "action": "create_ticket",
  "parameters": {
    "title": "Keyboard not working",
    "description": "The user's keyboard is not working.",
    "status": "OPEN"
  }
}

User: "Retrieve all open tickets."
JSON:
{
  "action": "list_tickets",
  "parameters": {
    "status": "OPEN"
  }
}

User: "Get details for ticket 3."
JSON:
{
  "action": "get_ticket",
  "parameters": {
    "id": 3
  }
}

User: "Update ticket 2 to be RESOLVED and say Replaced faulty cable."
JSON:
{
  "action": "update_ticket",
  "parameters": {
    "id": 2,
    "status": "RESOLVED",
    "resolution": "Replaced faulty cable"
  }
}

If the user wants to quit, use action "exit".
"""

    headers = {
        "Content-Type": "application/json",
        "api-key": api_key,
    }

    body = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input},
        ],
        "model": deployment,
        "response_format": {"type": "json_object"},
    }

    try:
        resp = requests.post(
            url,
            headers=headers,
            params=params,
            json=body,
            timeout=30,
        )
        resp.raise_for_status()
    except requests.RequestException as e:
        # Something went wrong with the HTTP call
        return {
            "action": "unknown",
            "parameters": {
                "error": f"Error calling Azure OpenAI: {e}"
            },
        }

    data = resp.json()

    # Chat Completions API: the JSON text is in choices[0].message.content
    # This is the response from the LLM that we need to parse
    # to get the action and parameters.
    # It will function as the bridge between the LLM and the API.
    try:
        response_content = data["choices"][0]["message"]["content"]
        plan = json.loads(response_content)
        return plan
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        # If we fail to parse the JSON, return an "unknown" plan
        return {
            "action": "unknown",
            "parameters": {
                "error": f"Failed to parse LLM plan: {e}",
                "raw_response": data,
            },
        }


# ============================
# AGENT: ORCHESTRATES LLM + MOCK API
# ============================

class TicketAgent:
    """
    The agent:
    - interprets the user message (via LLM)
    - calls the "tools" (the methods of the TicketingAPIClient)
    - handles 4xx errors and responds in a user-friendly way
    """

    def __init__(self, api_client: TicketingAPIClient):
        self.api_client = api_client

    def handle_user_input(self, user_input: str) -> str:
        # 1) Ask the LLM what to do
        plan = call_llm_to_plan_action(user_input)
        action = plan.get("action")
        params = plan.get("parameters", {}) or {}

        if action == "exit":
            return "Arrivederci! 👋"

        # 2) Try to execute the action with the Mock API
        #    And define agent responses
        try:
            if action == "create_ticket":
                ticket = self.api_client.create_ticket(
                    title=params.get("title", "No title"),
                    description=params.get("description", ""),
                    status=params.get("status", "OPEN"),
                    resolution=params.get("resolution"),
                    comments=params.get("comments"),
                )
                return f"Created ticket {ticket['id']} with status {ticket['status']}."

            elif action == "list_tickets":
                status = params.get("status")
                tickets = self.api_client.list_tickets(status=status)
                if not tickets:
                    if status:
                        return f"No tickets found with status {status}."
                    return "No tickets found."
                lines = [
                    f"- #{t['id']}: {t['title']} (status: {t['status']})"
                    for t in tickets
                ]
                return "Here are the tickets:\n" + "\n".join(lines)

            elif action == "get_ticket":
                ticket_id = int(params["id"])
                ticket = self.api_client.get_ticket(ticket_id)
                return (
                    f"Ticket #{ticket['id']} - {ticket['title']}\n"
                    f"Status: {ticket['status']}\n"
                    f"Description: {ticket['description']}\n"
                    f"Resolution: {ticket.get('resolution')}\n"
                    f"Comments: {ticket.get('comments')}"
                )

            elif action == "update_ticket":
                ticket_id = int(params["id"])
                ticket = self.api_client.update_ticket(
                    ticket_id=ticket_id,
                    title=params.get("title"),
                    description=params.get("description"),
                    status=params.get("status"),
                    resolution=params.get("resolution"),
                    comments=params.get("comments"),
                )
                return (
                    f"Updated ticket #{ticket['id']}.\n"
                    f"Status: {ticket['status']}\n"
                    f"Resolution: {ticket.get('resolution')}"
                )

            elif action == "delete_ticket":
                ticket_id = int(params["id"])
                self.api_client.delete_ticket(ticket_id)
                return f"Ticket #{ticket_id} has been deleted."

            else:
                return (
                    "I couldn't understand the requested action. "
                    "Please try rephrasing your request."
                )

        # 3) Smart handling of business logic errors (4xx)
        except BusinessLogicError as e:
            if e.status_code == 404:
                # E.g., non-existent ticket
                return (
                    "The ticket you requested does not exist. "
                    f"API detail: {e.detail}"
                )
            elif e.status_code == 422:
                # E.g., invalid status, or RESOLVED without resolution
                return (
                    "The request was rejected by the ticketing system: "
                    f"{e.detail}\n\n"
                    "Valid statuses are: OPEN, RESOLVED, CLOSED. "
                    "If you set status to RESOLVED, you must also provide a resolution note."
                )
            else:
                return f"Business logic error: {e}"

        except Exception as e:
            # Fallback for any other unexpected error
            return f"Unexpected error: {e}"


# ============================
# CLI (Command Line Interface)
# ============================

def main():
    api_client = TicketingAPIClient()
    agent = TicketAgent(api_client)

    print("Ticket Agent CLI")
    print("Type your request in natural language. Type 'exit' or 'quit' to stop.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if user_input.lower() in {"exit", "quit"}:
            print("Agent: Arrivederci! 👋")
            break

        response = agent.handle_user_input(user_input)
        print(f"Agent: {response}\n")


if __name__ == "__main__":
    main()
