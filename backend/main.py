from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(
    title="Mock Ticketing API",
    description="Simple in-memory ticketing system for the take-home assessment",
    version="1.0.0",
)


# Define the allowed statuses for tickets
class TicketStatus(str, Enum):
    OPEN = "OPEN"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


# Base model for a ticket (what data is needed to make a new ticket)
class TicketBase(BaseModel):
    title: str
    description: str
    status: TicketStatus = TicketStatus.OPEN
    resolution: Optional[str] = None  # text describing how it was resolved
    comments: Optional[str] = None # additional comments


# Model for creating a ticket (same as base)
class TicketCreate(TicketBase):
    pass


# Model for updating a ticket (all fields optional)
class TicketUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TicketStatus] = None
    resolution: Optional[str] = None
    comments: Optional[str] = None


# Full ticket model, including id and timestamps
class Ticket(TicketBase):
    id: int
    created: datetime
    updated: datetime


# In-memory "database": a dictionary + a counter for new ids
tickets_db: Dict[int, Ticket] = {}
next_ticket_id: int = 1


# Endpoint to create a new ticket
@app.post("/tickets", response_model=Ticket, status_code=201)
def create_ticket(ticket_data: TicketCreate):
    """
    Creates a new ticket by assigning ID,
    setting created/updated timestamps, and storing it in local memory.
    """
    global next_ticket_id

    now = datetime.utcnow()
    ticket = Ticket(
        id=next_ticket_id,
        created=now,
        updated=now,
        **ticket_data.dict(),
    )

    tickets_db[next_ticket_id] = ticket
    next_ticket_id += 1

    return ticket


# Endpoint to get all tickets (with optional status filter)
@app.get("/tickets", response_model=List[Ticket])
def list_tickets(status: Optional[TicketStatus] = None):
    """
    Returns all tickets, or only those with a specific status.
    Examples:
    - /tickets
    - /tickets?status=OPEN
    """
    tickets = list(tickets_db.values())

    if status is not None:
        tickets = [t for t in tickets if t.status == status]

    return tickets


# Endpoint to get a single ticket by id
@app.get("/tickets/{ticket_id}", response_model=Ticket)
def get_ticket(ticket_id: int):
    """
    Returns a specific ticket. 404 if it does not exist.
    """
    ticket = tickets_db.get(ticket_id)
    if ticket is None:
        # REQUIRED: Invalid ID -> 404
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


# Endpoint to update an existing ticket
@app.put("/tickets/{ticket_id}", response_model=Ticket)
def update_ticket(ticket_id: int, update_data: TicketUpdate):
    """
    Updates an existing ticket.
    - 404 if the id does not exist
    - 422 if the status is invalid (handled by the Enum + FastAPI)
    - (OPTIONAL) 422 if status = RESOLVED but the resolution note is missing
    """
    stored_ticket = tickets_db.get(ticket_id)
    if stored_ticket is None:
        # REQUIRED: Invalid ID -> 404
        raise HTTPException(status_code=404, detail="Ticket not found")

    # Convert the Pydantic object to a dict, ignoring fields that were not passed
    update_dict = update_data.dict(exclude_unset=True)

    # Determine what the new status and new resolution will be
    new_status = update_dict.get("status", stored_ticket.status)
    new_resolution = update_dict.get("resolution", stored_ticket.resolution)

    # OPTIONAL BUSINESS RULE:
    # If the status becomes RESOLVED but there is no resolution, return 422
    if new_status == TicketStatus.RESOLVED and not new_resolution:
        raise HTTPException(
            status_code=422,
            detail="Resolution note is required when status is RESOLVED.",
        )

    # Update the ticket fields
    updated_ticket_data = stored_ticket.dict()
    updated_ticket_data.update(update_dict)
    updated_ticket_data["updated"] = datetime.utcnow()

    updated_ticket = Ticket(**updated_ticket_data)
    tickets_db[ticket_id] = updated_ticket

    return updated_ticket


# Endpoint to delete a ticket
@app.delete("/tickets/{ticket_id}", status_code=204)
def delete_ticket(ticket_id: int):
    """
    Deletes a ticket. 404 if it does not exist.
    """
    if ticket_id not in tickets_db:
        raise HTTPException(status_code=404, detail="Ticket not found")

    del tickets_db[ticket_id]
    # 204 No Content = nothing is returned
    return
