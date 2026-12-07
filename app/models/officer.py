from datetime import datetime
from sqlalchemy import Column, String, Integer, Boolean, DateTime
from app.core.database import Base

class Officer(Base):
    __tablename__ = "officers"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False, default="")
    nip = Column(String, nullable=False, default="")
    role = Column(String, nullable=False, default="Inspektur Madya Pemeliharaan Jalan")
    sub_role = Column(String, nullable=False, default="Petugas Pemda - Tim Lapangan")
    agency = Column(String, nullable=False, default="Dinas PU Bina Marga & Pematusan")
    email = Column(String, unique=True, index=True, nullable=False)
    official_email = Column(String, nullable=True)
    completed_count = Column(Integer, default=0)
    accuracy_rate = Column(String, default="100%")
    photo_url = Column(String, nullable=True, default="")
    is_active = Column(Boolean, default=True)
    is_profile_completed = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
