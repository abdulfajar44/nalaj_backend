import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings:
    PROJECT_NAME: str = "Deteksi Jalan Pemda API"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Database
    DATABASE_URL: str = f"sqlite:///{os.path.join(BASE_DIR, 'nalaj_server.db')}"
    
    # Uploads
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    STATIC_URL: str = "/uploads"
    
    # Google OAuth
    GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "")
    
    # Secret Key for JWT (Optional security)
    SECRET_KEY: str = os.getenv("SECRET_KEY", "super-secret-key-nalaj-pemda-2024")

settings = Settings()
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
