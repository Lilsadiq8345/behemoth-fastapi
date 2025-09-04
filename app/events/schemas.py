import datetime as dt
from typing import Literal, Optional
from pydantic import BaseModel, Field

StatusLiteral = Literal["upcoming", "completed", "cancelled"]


class TaskCreateSchema(BaseModel):
    title: str
    description: str | None = None


class TaskResponseSchema(BaseModel):
    id: str
    title: str
    description: str | None


class EventCreateSchema(BaseModel):
    title: str
    description: str | None = None
    date: dt.date
    location: str | None = None


class EventUpdateSchema(BaseModel):
    title: str | None = None
    description: str | None = None
    date: Optional[dt.date] = None
    location: str | None = None


class EventStatusUpdateSchema(BaseModel):
    status: StatusLiteral


class EventResponseSchema(BaseModel):
    id: str
    owner_id: str
    title: str
    description: str | None
    date: dt.date
    location: str | None
    status: StatusLiteral
    tasks: list[TaskResponseSchema] = Field(default_factory=list)
