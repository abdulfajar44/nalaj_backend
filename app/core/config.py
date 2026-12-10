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
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))

    # Google OAuth (matches Flutter serverClientId)
    GOOGLE_CLIENT_ID: str = os.getenv(
        "GOOGLE_CLIENT_ID",
        "159185126576-d0qa5rbo6p7f4vn5a61tao887i3c20l5.apps.googleusercontent.com",
    )
    
    # Secret Key for JWT (Optional security)
    SECRET_KEY: str = os.getenv("SECRET_KEY", "super-secret-key-nalaj-pemda-2024")

settings = Settings()
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
