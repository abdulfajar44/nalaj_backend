from typing import Optional
from pydantic import BaseModel
from app.schemas.officer import OfficerResponse

class GoogleAuthRequest(BaseModel):
    id_token: str
    email: Optional[str] = None
    name: Optional[str] = None
    photo_url: Optional[str] = None

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    officer: OfficerResponse
