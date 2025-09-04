from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class Logo(BaseModel):
    id: str = Field(alias="_id")
    filename: str
    original_filename: str
    file_path: str
    file_size: str
    mime_type: str
    is_active: bool = Field(default=True)
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {
        "populate_by_name": True,
    }
