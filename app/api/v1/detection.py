import os
import uuid
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.yolo_service import yolo_service

router = APIRouter()
UPLOAD_DIR = os.path.abspath("uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/analyze")
async def analyze_road_image(file: UploadFile = File(...)):
    """
    Upload road inspection image, execute YOLOv8 detection,
    and return detected defects, bounding boxes, and severity.
    """
    # Validate mime type / extension
    content_type = (file.content_type or "").lower()
    file_ext = os.path.splitext(file.filename or "")[1].lower() or ".jpg"
    allowed_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

    # Accept any image mime, generic octet-stream, or standard image extensions
    is_valid = (
        not content_type
        or content_type.startswith("image/")
        or content_type == "application/octet-stream"
        or file_ext in allowed_extensions
    )
    if not is_valid:
        raise HTTPException(status_code=400, detail="Hanya file gambar (.jpg, .jpeg, .png) yang diperbolehkan.")

    unique_filename = f"insp_{uuid.uuid4().hex[:10]}{file_ext}"
    saved_path = os.path.join(UPLOAD_DIR, unique_filename)

    # Save uploaded image to local uploads folder (Free SQLite & local storage)
    with open(saved_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Run AI / YOLO Detection
    detection_result = yolo_service.detect(saved_path)

    # Construct public URL
    image_url = f"/uploads/{unique_filename}"
    detection_result["image_path"] = image_url

    return detection_result
