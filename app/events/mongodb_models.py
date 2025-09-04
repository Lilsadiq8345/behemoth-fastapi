from datetime import datetime, date, timezone
from typing import Optional, List
from pydantic import BaseModel, Field


class Task(BaseModel):
    id: str = Field(alias="_id")
    event_id: str
    title: str
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {
        "populate_by_name": True,
    }


class Event(BaseModel):
    id: str = Field(alias="_id")
    owner_id: str
    title: str
    description: Optional[str] = None
    date: date
    location: Optional[str] = None
    status: str = Field(default="upcoming")  # upcoming | completed | cancelled
    tasks: List[Task] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {
        "populate_by_name": True,
    }
