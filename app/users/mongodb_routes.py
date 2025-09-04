from fastapi import APIRouter, Depends, HTTPException, status

from app.common.mongodb_dependencies import get_db
from app.common.mongodb_auth import get_current_user, require_admin
from app.common.security import hash_password, verify_password
from app.core.settings import get_settings

from app.users.schemas import (
    TokenResponseSchema,
    UserCreateSchema,
    UserLoginSchema,
)
from app.common.auth import TokenGenerator


router = APIRouter()


@router.get("/me")
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current user information"""
    return {
        "user_id": current_user["_id"],
        "email": current_user["email"],
        "role": current_user["role"],
        "full_user": current_user,
    }


@router.post("/signup", status_code=201)
async def signup(
    payload: UserCreateSchema,
    db=Depends(get_db),
):
    # Check if email exists
    existing = await db.users.find_one({"email": payload.email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email already in use"
        )

    password_hash = await hash_password(raw=payload.password)
    user_data = {
        "email": payload.email,
        "password_hash": password_hash,
        "full_name": payload.full_name,
        "role": "user",
        "is_active": True,
    }

    result = await db.users.insert_one(user_data)
    user = await db.users.find_one({"_id": result["inserted_id"]})

    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "full_name": user["full_name"],
        "role": user["role"],
    }


@router.post("/login", response_model=TokenResponseSchema)
async def login(payload: UserLoginSchema, db=Depends(get_db)):
    user = await db.users.find_one({"email": payload.email})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )

    if not await verify_password(raw=payload.password, hashed=user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )

    settings = get_settings()
    token_generator = TokenGenerator(
        secret_key=settings.JWT_SECRET_KEY, expire_in=settings.JWT_EXPIRE_MINUTES
    )
    sub = f"user-{user['_id']}"
    access_token = await token_generator.generate(sub=sub)
    return TokenResponseSchema(access_token=access_token)


@router.post("/promote-to-admin/{user_id}")
async def promote_to_admin(
    user_id: str,
    current_admin: dict = Depends(require_admin),
    db=Depends(get_db),
):
    """Promote a user to admin role (admin only)"""
    user = await db.users.find_one({"_id": user_id})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    await db.users.update_one({"_id": user_id}, {"$set": {"role": "admin"}})

    return {"message": f"User {user['email']} promoted to admin successfully"}


@router.post("/create-admin")
async def create_admin_user(
    payload: UserCreateSchema,
    db=Depends(get_db),
):
    """Create an admin user directly (for initial setup)"""
    # Check if email exists
    existing = await db.users.find_one({"email": payload.email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email already in use"
        )

    password_hash = await hash_password(raw=payload.password)
    user_data = {
        "email": payload.email,
        "password_hash": password_hash,
        "full_name": payload.full_name,
        "role": "admin",  # Set as admin directly
        "is_active": True,
    }

    result = await db.users.insert_one(user_data)
    user = await db.users.find_one({"_id": result["inserted_id"]})

    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "full_name": user["full_name"],
        "role": user["role"],
    }
