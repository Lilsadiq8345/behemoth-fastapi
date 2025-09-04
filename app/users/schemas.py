from pydantic import BaseModel, EmailStr, Field


class UserCreateSchema(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str | None = None


class UserLoginSchema(BaseModel):
    email: EmailStr
    password: str


class UserResponseSchema(BaseModel):
    id: str
    email: EmailStr
    full_name: str | None
    role: str


class TokenResponseSchema(BaseModel):
    access_token: str
    token_type: str = "bearer"



