import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from app.core.auth_utils import extract_officer_id_from_token
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.officer import Officer
from app.schemas.auth import GoogleAuthRequest, TokenResponse
from app.schemas.officer import OfficerResponse
from app.services.google_auth import google_auth_service

router = APIRouter()

@router.post("/login-google", response_model=TokenResponse)
def login_with_google(request: GoogleAuthRequest, db: Session = Depends(get_db)):
    """
    Authenticate user using Google OAuth ID Token or Google Account credentials.
    If new user: creates officer in SQLite with is_profile_completed=False.
    If existing: loads officer from SQLite and marks as active.
    """
    email = request.email
    name = request.name

    if not email:
        payload = google_auth_service.verify_token(request.id_token)
        email = payload.get("email")
        if not name:
            name = payload.get("name")

    if not email:
        raise HTTPException(status_code=400, detail="Email Google tidak ditemukan")

    # Check if officer exists in SQLite
    officer = db.query(Officer).filter(Officer.email == email).first()
    if not officer:
        # Brand new officer from Google
        officer = Officer(
            id=f"OFFICER-{uuid.uuid4().hex[:6].upper()}",
            name=name or "",
            nip="",
            role="Penilik Jalan",
            sub_role="Petugas Pemda - Tim Lapangan",
            agency="Dinas PUPR Kabupaten/Kota — Bidang Bina Marga",
            email=email,
            official_email=email,
            completed_count=0,
            accuracy_rate="100%",
            is_active=True,
            is_profile_completed=False,
            updated_at=datetime.utcnow()
        )
        db.add(officer)
    else:
        # Existing officer returning
        if name and not officer.name:
            officer.name = name
        officer.is_active = True
        officer.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(officer)

    token = f"nalaj_token_{officer.id}_{uuid.uuid4().hex[:12]}"
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        officer=OfficerResponse.model_validate(officer)
    )

@router.post("/logout")
def logout(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Deactivate only the requesting officer session upon logout."""
    officer_id = extract_officer_id_from_token(authorization)
    if officer_id:
        db.query(Officer).filter(Officer.id == officer_id).update({"is_active": False})
        db.commit()
    return {"message": "Berhasil keluar dari akun"}

