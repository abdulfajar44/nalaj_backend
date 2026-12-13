from typing import Optional
from fastapi import Header
from sqlalchemy.orm import Session
from app.models.officer import Officer


def extract_officer_id_from_token(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    token = authorization.strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    # Format token: nalaj_token_<OFFICER_ID>_<hex>
    if token.startswith("nalaj_token_"):
        parts = token.split("_")
        if len(parts) >= 4 and parts[2]:
            return parts[2]
    return None


def get_officer_from_request(
    db: Session,
    authorization: Optional[str] = None,
) -> Optional[Officer]:
    officer_id = extract_officer_id_from_token(authorization)
    if not officer_id:
        return None
    return db.query(Officer).filter(Officer.id == officer_id).first()
