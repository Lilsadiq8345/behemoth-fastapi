from pydantic import BaseModel
from typing import Optional


class LogoUploadSchema(BaseModel):
    description: Optional[str] = None


class LogoResponseSchema(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_path: str
    file_size: str
    mime_type: str
    is_active: bool
    description: Optional[str]
    url: str


class LogoUpdateSchema(BaseModel):
    description: Optional[str] = None
    is_active: Optional[bool] = None


class AdminDirectorySchema(BaseModel):
    path: str
    files: list[dict]
    directories: list[str]
    total_files: int
    total_directories: int


class AdminDirectoryResponseSchema(BaseModel):
    path: str
    files: list[dict]
    directories: list[str]
    total_files: int
    total_directories: int
