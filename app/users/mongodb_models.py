from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, EmailStr


class User(BaseModel):
    id: str = Field(alias="_id")
    email: EmailStr
    password_hash: str
    full_name: Optional[str] = None
    role: str = Field(default="user")  # 'user' | 'admin'
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {
        "populate_by_name": True,
    }
