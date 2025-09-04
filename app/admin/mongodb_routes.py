import uuid
from pathlib import Path
from typing import Optional
from datetime import date, datetime

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile

from app.common.mongodb_auth import require_admin
from app.common.mongodb_dependencies import get_db
from app.common.schemas import ResponseSchema
from app.admin.schemas import LogoUpdateSchema

router = APIRouter()

# Ensure uploads directory exists
UPLOAD_DIR = Path("app/static/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.get("/events", response_model=ResponseSchema)
async def admin_list_events(
    db=Depends(get_db),
    _admin=Depends(require_admin),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None, description="Search events by title"),
    status_filter: Optional[str] = Query(
        None, description="Filter by status: upcoming, completed, cancelled"
    ),
    date_from: Optional[date] = Query(None, description="Filter events from this date"),
    date_to: Optional[date] = Query(None, description="Filter events until this date"),
):
    """List all events (admin only) with search, filtering, and pagination"""
    # Fetch all events (mock DB returns list); in real DB, compose query
    events = await db.events.find({})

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


@router.post("/logo/upload", response_model=ResponseSchema, status_code=201)
async def upload_logo(
    file: UploadFile = File(...),
    description: Optional[str] = None,
    db=Depends(get_db),
    _user=Depends(require_admin),
):
    """Upload a new logo file"""
    # Validate file type
    allowed_types = ["image/png", "image/jpeg", "image/jpg", "image/svg+xml"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400, detail="Only PNG, JPEG, JPG, and SVG files are allowed"
        )

    # Validate file size (5MB max)
    file_size = 0
    content = await file.read()
    file_size = len(content)
    if file_size > 5 * 1024 * 1024:  # 5MB
        raise HTTPException(status_code=400, detail="File size must be less than 5MB")

    # Generate unique filename
    file_extension = Path(file.filename).suffix
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = UPLOAD_DIR / unique_filename

    # Save file
    with open(file_path, "wb") as buffer:
        buffer.write(content)

    # Deactivate all other logos
    await db.logos.update_many({}, {"$set": {"is_active": False}})

    # Create logo record
    logo_data = {
        "filename": unique_filename,
        "original_filename": file.filename,
        "file_path": str(file_path),
        "file_size": f"{file_size} bytes",
        "mime_type": file.content_type,
        "is_active": True,
        "description": description,
    }

    result = await db.logos.insert_one(logo_data)
    logo = await db.logos.find_one({"_id": result["inserted_id"]})

    return {
        "msg": "Logo uploaded successfully",
        "data": {
            "id": logo["_id"],
            "filename": logo["filename"],
            "original_filename": logo["original_filename"],
            "file_size": logo["file_size"],
            "mime_type": logo["mime_type"],
            "is_active": logo["is_active"],
            "description": logo["description"],
        },
        "logo_url": f"/static/uploads/{logo['filename']}",
    }


@router.get("/logos", response_model=ResponseSchema)
async def list_logos(
    db=Depends(get_db),
    _user=Depends(require_admin),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
):
    """List all uploaded logos with pagination"""
    logos = await db.logos.find({})
    total = len(logos)
    logos = logos[skip : skip + limit]

    return {
        "msg": "Logos retrieved",
        "data": {
            "items": [
                {
                    "id": logo["_id"],
                    "filename": logo["filename"],
                    "original_filename": logo["original_filename"],
                    "file_size": logo["file_size"],
                    "mime_type": logo["mime_type"],
                    "is_active": logo["is_active"],
                    "description": logo["description"],
                    "created_at": logo.get("created_at"),
                }
                for logo in logos
            ],
            "total": total,
            "page": (skip // limit) + 1,
            "size": limit,
            "pages": (total + limit - 1) // limit,
        },
        "logo_url": "/static/logo.svg",
    }


@router.get("/logo/active", response_model=ResponseSchema)
async def get_active_logo(
    db=Depends(get_db),
    _user=Depends(require_admin),
):
    """Get the currently active logo"""
    logo = await db.logos.find_one({"is_active": True})

    if not logo:
        return {
            "msg": "No active logo found",
            "data": None,
            "logo_url": "/static/logo.svg",
        }

    return {
        "msg": "Active logo retrieved",
        "data": {
            "id": logo["_id"],
            "filename": logo["filename"],
            "original_filename": logo["original_filename"],
            "file_size": logo["file_size"],
            "mime_type": logo["mime_type"],
            "is_active": logo["is_active"],
            "description": logo["description"],
        },
        "logo_url": f"/static/uploads/{logo['filename']}",
    }


@router.patch("/logo/{logo_id}", response_model=ResponseSchema)
async def update_logo(
    logo_id: str,
    payload: LogoUpdateSchema,
    db=Depends(get_db),
    _user=Depends(require_admin),
):
    """Update logo details"""
    logo = await db.logos.find_one({"_id": logo_id})
    if not logo:
        raise HTTPException(status_code=404, detail="Logo not found")

    update_data = {}
    if payload.description is not None:
        update_data["description"] = payload.description
    if payload.is_active is not None:
        update_data["is_active"] = payload.is_active
        # If activating this logo, deactivate all others
        if payload.is_active:
            await db.logos.update_many(
                {"_id": {"$ne": logo_id}}, {"$set": {"is_active": False}}
            )

    if update_data:
        await db.logos.update_one({"_id": logo_id}, {"$set": update_data})
        logo = await db.logos.find_one({"_id": logo_id})

    return {
        "msg": "Logo updated",
        "data": {
            "id": logo["_id"],
            "filename": logo["filename"],
            "original_filename": logo["original_filename"],
            "file_size": logo["file_size"],
            "mime_type": logo["mime_type"],
            "is_active": logo["is_active"],
            "description": logo["description"],
        },
        "logo_url": f"/static/uploads/{logo['filename']}",
    }


@router.delete("/logo/{logo_id}", response_model=ResponseSchema)
async def delete_logo(
    logo_id: str,
    db=Depends(get_db),
    _user=Depends(require_admin),
):
    """Delete a logo"""
    logo = await db.logos.find_one({"_id": logo_id})
    if not logo:
        raise HTTPException(status_code=404, detail="Logo not found")

    # Delete file from filesystem
    file_path = Path(logo["file_path"])
    if file_path.exists():
        file_path.unlink()

    # Delete from database
    await db.logos.delete_one({"_id": logo_id})

    return {
        "msg": "Logo deleted",
        "data": None,
        "logo_url": "/static/logo.svg",
    }


@router.get("/directory", response_model=ResponseSchema)
async def browse_directory(
    path: str = Query("app/static", description="Directory path to browse"),
    db=Depends(get_db),
    _user=Depends(require_admin),
):
    """Browse directory structure (admin only)"""
    # Security: Only allow browsing within app/static
    if not path.startswith("app/static"):
        raise HTTPException(status_code=403, detail="Access denied")

    try:
        dir_path = Path(path)
        if not dir_path.exists():
            raise HTTPException(status_code=404, detail="Directory not found")

        items = []
        for item in sorted(dir_path.iterdir()):
            items.append(
                {
                    "name": item.name,
                    "type": "directory" if item.is_dir() else "file",
                    "size": item.stat().st_size if item.is_file() else None,
                    "path": str(item),
                }
            )

        return {
            "msg": "Directory contents retrieved",
            "data": {
                "path": path,
                "items": items,
            },
            "logo_url": "/static/logo.svg",
        }
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error browsing directory: {str(e)}"
        )
