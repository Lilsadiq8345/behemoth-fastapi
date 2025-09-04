from datetime import date, datetime, timezone
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query

from app.common.mongodb_auth import get_current_user, require_admin
from app.common.mongodb_dependencies import get_db
from app.common.schemas import ResponseSchema
from app.events.schemas import (
    EventCreateSchema,
    EventStatusUpdateSchema,
    EventUpdateSchema,
    TaskCreateSchema,
)

router = APIRouter()


@router.post("", response_model=ResponseSchema, status_code=201)
async def create_event(
    payload: EventCreateSchema,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a new event"""
    event_data = {
        "owner_id": current_user["_id"],
        "title": payload.title,
        "description": payload.description,
        "date": payload.date.isoformat(),
        "location": payload.location,
        "status": "upcoming",
        "tasks": [],
    }

    result = await db.events.insert_one(event_data)
    event = await db.events.find_one({"_id": result["inserted_id"]})

    return {
        "msg": "Event created",
        "data": {
            "id": event["_id"],
            "title": event["title"],
            "description": event["description"],
            "date": event["date"],
            "location": event["location"],
            "status": event["status"],
            "owner_id": event["owner_id"],
        },
        "logo_url": "/static/logo.svg",
    }


@router.get("", response_model=ResponseSchema)
async def list_events(
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None, description="Search events by title"),
    status_filter: Optional[str] = Query(
        None, description="Filter by status: upcoming, completed, cancelled"
    ),
    date_from: Optional[date] = Query(None, description="Filter events from this date"),
    date_to: Optional[date] = Query(None, description="Filter events until this date"),
):
    """List events for the current user with search, filtering, and pagination"""
    # Base filter for user's events
    filter_dict = {"owner_id": current_user["_id"]}

    # Get all events first (in real MongoDB, you'd build the filter properly)
    events = await db.events.find(filter_dict)

    # Apply search filter
    if search:
        events = [e for e in events if search.lower() in e.get("title", "").lower()]

    # Apply status filter
    if status_filter:
        events = [e for e in events if e.get("status") == status_filter]

    # Apply date range filters
    if date_from:
        events = [
            e
            for e in events
            if datetime.fromisoformat(e.get("date", "")).date() >= date_from
        ]
    if date_to:
        events = [
            e
            for e in events
            if datetime.fromisoformat(e.get("date", "")).date() <= date_to
        ]

    # Sort by date (newest first)
    events.sort(key=lambda x: x.get("date", ""), reverse=True)

    # Apply pagination
    total = len(events)
    events = events[skip : skip + limit]

    return {
        "msg": "Events retrieved",
        "data": {
            "items": [
                {
                    "id": event["_id"],
                    "title": event["title"],
                    "description": event["description"],
                    "date": event["date"],
                    "location": event["location"],
                    "status": event["status"],
                    "owner_id": event["owner_id"],
                    "tasks_count": len(event.get("tasks", [])),
                }
                for event in events
            ],
            "total": total,
            "page": (skip // limit) + 1,
            "size": limit,
            "pages": (total + limit - 1) // limit,
        },
        "logo_url": "/static/logo.svg",
    }


@router.get("/{event_id}", response_model=ResponseSchema)
async def get_event(
    event_id: str,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get a specific event"""
    event = await db.events.find_one({"_id": event_id})

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if event["owner_id"] != current_user["_id"] and current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Access denied")

    return {
        "msg": "Event retrieved",
        "data": {
            "id": event["_id"],
            "title": event["title"],
            "description": event["description"],
            "date": event["date"],
            "location": event["location"],
            "status": event["status"],
            "owner_id": event["owner_id"],
            "tasks": event.get("tasks", []),
        },
        "logo_url": "/static/logo.svg",
    }


@router.patch("/{event_id}", response_model=ResponseSchema)
async def update_event(
    event_id: str,
    payload: EventUpdateSchema,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Update an event"""
    event = await db.events.find_one({"_id": event_id})

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if event["owner_id"] != current_user["_id"]:
        raise HTTPException(status_code=403, detail="Access denied")

    update_data = {}
    if payload.title is not None:
        update_data["title"] = payload.title
    if payload.description is not None:
        update_data["description"] = payload.description
    if payload.date is not None:
        update_data["date"] = payload.date.isoformat()
    if payload.location is not None:
        update_data["location"] = payload.location

    if update_data:
        await db.events.update_one({"_id": event_id}, {"$set": update_data})
        event = await db.events.find_one({"_id": event_id})

    return {
        "msg": "Event updated",
        "data": {
            "id": event["_id"],
            "title": event["title"],
            "description": event["description"],
            "date": event["date"],
            "location": event["location"],
            "status": event["status"],
            "owner_id": event["owner_id"],
        },
        "logo_url": "/static/logo.svg",
    }


@router.delete("/{event_id}", response_model=ResponseSchema)
async def delete_event(
    event_id: str,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Delete an event"""
    event = await db.events.find_one({"_id": event_id})

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if event["owner_id"] != current_user["_id"]:
        raise HTTPException(status_code=403, detail="Access denied")

    await db.events.delete_one({"_id": event_id})

    return {
        "msg": "Event deleted",
        "data": None,
        "logo_url": "/static/logo.svg",
    }


@router.patch("/{event_id}/status", response_model=ResponseSchema)
async def update_event_status(
    event_id: str,
    payload: EventStatusUpdateSchema,
    db=Depends(get_db),
    admin_user: dict = Depends(require_admin),
):
    """Update event status (admin only)"""
    event = await db.events.find_one({"_id": event_id})

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    await db.events.update_one({"_id": event_id}, {"$set": {"status": payload.status}})

    updated_event = await db.events.find_one({"_id": event_id})

    return {
        "msg": "Event status updated",
        "data": {
            "id": updated_event["_id"],
            "title": updated_event["title"],
            "status": updated_event["status"],
        },
        "logo_url": "/static/logo.svg",
    }


# Task Management Endpoints


@router.post("/{event_id}/tasks", response_model=ResponseSchema, status_code=201)
async def create_task(
    event_id: str,
    payload: TaskCreateSchema,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a task for an event"""
    event = await db.events.find_one({"_id": event_id})

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if event["owner_id"] != current_user["_id"]:
        raise HTTPException(status_code=403, detail="Access denied")

    task_data = {
        "id": str(uuid.uuid4()),
        "event_id": event_id,
        "title": payload.title,
        "description": payload.description,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    # Add task to event's tasks array
    await db.events.update_one({"_id": event_id}, {"$push": {"tasks": task_data}})

    return {
        "msg": "Task created",
        "data": task_data,
        "logo_url": "/static/logo.svg",
    }


@router.get("/{event_id}/tasks", response_model=ResponseSchema)
async def list_tasks(
    event_id: str,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List tasks for an event"""
    event = await db.events.find_one({"_id": event_id})

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if event["owner_id"] != current_user["_id"] and current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Access denied")

    tasks = event.get("tasks", [])

    return {
        "msg": "Tasks retrieved",
        "data": {
            "items": tasks,
            "total": len(tasks),
        },
        "logo_url": "/static/logo.svg",
    }


@router.patch("/{event_id}/tasks/{task_id}", response_model=ResponseSchema)
async def update_task(
    event_id: str,
    task_id: str,
    payload: TaskCreateSchema,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Update a task"""
    event = await db.events.find_one({"_id": event_id})

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if event["owner_id"] != current_user["_id"]:
        raise HTTPException(status_code=403, detail="Access denied")

    tasks = event.get("tasks", [])
    task_index = None

    for i, task in enumerate(tasks):
        if task.get("id") == task_id:
            task_index = i
            break

    if task_index is None:
        raise HTTPException(status_code=404, detail="Task not found")

    # Update the task
    tasks[task_index].update(
        {
            "title": payload.title,
            "description": payload.description,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
    )

    await db.events.update_one({"_id": event_id}, {"$set": {"tasks": tasks}})

    return {
        "msg": "Task updated",
        "data": tasks[task_index],
        "logo_url": "/static/logo.svg",
    }


@router.delete("/{event_id}/tasks/{task_id}", response_model=ResponseSchema)
async def delete_task(
    event_id: str,
    task_id: str,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Delete a task"""
    event = await db.events.find_one({"_id": event_id})

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if event["owner_id"] != current_user["_id"]:
        raise HTTPException(status_code=403, detail="Access denied")

    tasks = event.get("tasks", [])
    updated_tasks = [task for task in tasks if task.get("id") != task_id]

    if len(updated_tasks) == len(tasks):
        raise HTTPException(status_code=404, detail="Task not found")

    await db.events.update_one({"_id": event_id}, {"$set": {"tasks": updated_tasks}})

    return {
        "msg": "Task deleted",
        "data": None,
        "logo_url": "/static/logo.svg",
    }
