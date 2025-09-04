from typing import Literal
from fastapi import Depends, Header, HTTPException, Request, status

from app.common.auth import TokenGenerator
from app.common.exceptions import Unauthorized
from app.common.types import PaginationParamsType
from app.common.mongodb_dependencies import get_db
from app.core.settings import get_settings


def pagination_params(
    q: str | None = None,
    page: int = 1,
    size: int = 10,
    order_by: Literal["asc", "desc"] = "desc",
):
    """
    Helper Dependency for pagination
    """
    return PaginationParamsType(q=q, page=page, size=size, order_by=order_by)


async def get_current_user(
    request: Request,
    authorization: str | None = Header(default=None, alias="Authorization"),
    db=Depends(get_db),
):
    """
    Extract current user from Authorization header (Bearer token).
    """
    if not authorization or not authorization.lower().startswith("bearer "):
        raise Unauthorized("Missing or invalid Authorization header")

    token = authorization.split(" ", 1)[1].strip()

    settings = get_settings()
    token_generator = TokenGenerator(
        secret_key=settings.JWT_SECRET_KEY,
        expire_in=settings.JWT_EXPIRE_MINUTES,
    )
    user_id = await token_generator.verify(token=token, sub_head="user")

    # Verify user exists in MongoDB
    user = await db.users.find_one({"_id": user_id})
    if not user:
        raise Unauthorized("User not found")
    return user


def require_admin(user: dict = Depends(get_current_user)):
    """
    Ensure current user has admin role.
    """
    if user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return user
