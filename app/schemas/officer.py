from typing import Optional
from pydantic import BaseModel

class OfficerBase(BaseModel):
    name: str = ""
    nip: str = ""
    role: str = "Penilik Jalan"
    sub_role: str = "Petugas Pemda - Tim Lapangan"
    agency: str = "Dinas PUPR Kabupaten/Kota — Bidang Bina Marga"
    email: str = ""
    official_email: Optional[str] = ""
    completed_count: int = 0
    accuracy_rate: str = "100%"
    photo_url: Optional[str] = ""
    is_profile_completed: bool = False

class OfficerUpdate(BaseModel):
    name: Optional[str] = None
    nip: Optional[str] = None
    role: Optional[str] = None
    sub_role: Optional[str] = None
    agency: Optional[str] = None
    official_email: Optional[str] = None
    is_profile_completed: Optional[bool] = None

class OfficerResponse(OfficerBase):
    id: str

    class Config:
        from_attributes = True
