import io
import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile
from app.core.auth_utils import get_officer_from_request
from PIL import Image, ImageOps
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.models.inspection import Inspection
from app.models.officer import Officer
from app.schemas.officer import OfficerUpdate, OfficerResponse

router = APIRouter()


def _get_active_officer(db: Session, authorization: Optional[str]) -> Officer:
    """Fetch the officer identified by the Bearer token."""
    officer = get_officer_from_request(db, authorization)
    if not officer:
        raise HTTPException(
            status_code=401,
            detail="Sesi login belum ditemukan. Silakan login dengan Google terlebih dahulu.",
        )
    return officer


def _build_officer_response(officer: Officer, db: Session) -> OfficerResponse:
    """Attach live inspection count and average AI confidence for this officer."""
    total_inspections = (
        db.query(func.count(Inspection.id))
        .filter(Inspection.officer_id == officer.id)
        .scalar()
        or 0
    )
    avg_confidence = (
        db.query(func.avg(Inspection.confidence))
        .filter(Inspection.officer_id == officer.id)
        .scalar()
    )
    avg_str = f"{avg_confidence:.1f}%" if avg_confidence is not None else "0.0%"

    resp = OfficerResponse.model_validate(officer)
    resp.completed_count = total_inspections
    resp.accuracy_rate = avg_str
    return resp


@router.get("", response_model=OfficerResponse)
def get_current_officer(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Fetch the currently active / logged in officer profile with live stats."""
    officer = _get_active_officer(db, authorization)
    return _build_officer_response(officer, db)


@router.put("", response_model=OfficerResponse)
def update_officer(
    update_data: OfficerUpdate,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """
    Update officer information (Data Petugas).
    Automatically marks is_profile_completed = True once saved.
    """
    officer = _get_active_officer(db, authorization)

    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        if value is not None:
            setattr(officer, key, value)

    # When user saves their profile data, mark profile as completed
    officer.is_profile_completed = True
    officer.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(officer)
    return _build_officer_response(officer, db)


@router.post("/photo", response_model=OfficerResponse)
async def upload_profile_photo(
    file: UploadFile = File(...),
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Upload and save officer profile avatar photo with EXIF orientation fix."""
    officer = _get_active_officer(db, authorization)
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="File foto kosong.")

    try:
        with Image.open(io.BytesIO(contents)) as raw_img:
            img = ImageOps.exif_transpose(raw_img).convert("RGB")
            img.thumbnail((512, 512), Image.Resampling.LANCZOS)
            filename = f"avatar_{officer.id}_{uuid.uuid4().hex[:8]}.jpg"
            save_path = settings.UPLOAD_DIR / filename
            img.save(save_path, format="JPEG", quality=88)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Format gambar tidak valid: {exc}")

    officer.photo_url = f"/uploads/{filename}"
    officer.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(officer)
    return _build_officer_response(officer, db)
