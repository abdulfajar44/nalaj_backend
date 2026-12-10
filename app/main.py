import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from sqlalchemy import text
from app.core.config import settings
from app.core.database import engine, Base
from app.api.v1.router import api_router
import app.models.officer
import app.models.inspection

# Ensure database tables exist in SQLite
Base.metadata.create_all(bind=engine)

# Safe lightweight column migration for existing SQLite databases
with engine.begin() as conn:
    cols = [row[1] for row in conn.execute(text("PRAGMA table_info(officers)")).fetchall()]
    if "photo_url" not in cols:
        conn.execute(text("ALTER TABLE officers ADD COLUMN photo_url VARCHAR DEFAULT ''"))
    insp_cols = [row[1] for row in conn.execute(text("PRAGMA table_info(inspections)")).fetchall()]
    if "recommendation_json" not in insp_cols:
        conn.execute(text("ALTER TABLE inspections ADD COLUMN recommendation_json TEXT DEFAULT '{}'"))
    if "officer_id" not in insp_cols:
        conn.execute(text("ALTER TABLE inspections ADD COLUMN officer_id VARCHAR"))
        first_officer = conn.execute(text("SELECT id FROM officers ORDER BY rowid ASC LIMIT 1")).fetchone()
        if first_officer:
            conn.execute(
                text("UPDATE inspections SET officer_id = :oid WHERE officer_id IS NULL"),
                {"oid": first_officer[0]},
            )

# Ensure uploads directory exists
UPLOAD_DIR = os.path.abspath("uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Backend REST API & AI Detection Service for NALAJ Road Inspection App",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS for Flutter Mobile, Web, and Emulators
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploaded inspection photos statically
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# Mount API v1 router
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/", include_in_schema=False)
def root():
    """Redirect root to interactive Swagger API documentation."""
    return RedirectResponse(url="/docs")

@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "online",
        "service": settings.PROJECT_NAME,
        "database": "SQLite (Local Free Storage)",
        "ai_engine": "YOLOv8 Computer Vision"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
