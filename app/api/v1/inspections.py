import uuid
import json
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from app.core.auth_utils import extract_officer_id_from_token
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.inspection import Inspection
from app.models.officer import Officer
from app.services.pdf_service import PDFReportService
from app.schemas.inspection import (
    InspectionCreate,
    InspectionResponse,
    DashboardStatsResponse,
)

router = APIRouter()


def _get_active_officer_id(db: Session, authorization: Optional[str] = None) -> Optional[str]:
    return extract_officer_id_from_token(authorization)


def _format_relative_time(
    created_at: Optional[datetime],
    fallback_date: Optional[str] = None,
) -> str:
    if not created_at:
        return "Baru saja"
    diff = datetime.now() - created_at
    seconds = int(diff.total_seconds())
    if seconds < 60:
        return "Baru saja"
    minutes = seconds // 60
    if minutes < 60:
        return f"{minutes} menit lalu"
    hours = minutes // 60
    if hours < 24:
        return f"{hours} jam lalu"
    days = hours // 24
    if days == 1:
        return "Kemarin"
    if days < 7:
        return f"{days} hari lalu"
    return fallback_date or created_at.strftime("%d %b %Y")


def _to_response(item: Inspection) -> InspectionResponse:
    return InspectionResponse(
        id=item.id,
        road_name=item.road_name,
        district=item.district,
        full_location=item.full_location,
        coordinates=item.coordinates,
        gps_accuracy=item.gps_accuracy,
        time=item.time,
        date=item.date,
        relative_time=_format_relative_time(item.created_at, item.date),
        defect_type=item.defect_type,
        confidence=item.confidence,
        severity=item.severity,
        defect_count=item.defect_count,
        estimated_dimensions=item.estimated_dimensions,
        notes=item.notes,
        image_path=item.image_path,
        is_normal=item.is_normal,
        bounding_boxes=item.bounding_boxes,
        recommendation=item.recommendation,
        created_at=item.created_at,
    )


@router.get("", response_model=List[InspectionResponse])
def get_inspections(
    authorization: Optional[str] = Header(default=None),
    severity: Optional[str] = Query(
        None,
        description="Filter by severity or condition: Semua, Tinggi, Sedang, Rendah, Ada Kerusakan, Normal",
    ),
    db: Session = Depends(get_db),
):
    """Fetch inspections belonging to the currently active officer."""
    officer_id = _get_active_officer_id(db, authorization)
    if not officer_id:
        return []

    query = db.query(Inspection).filter(Inspection.officer_id == officer_id)
    if severity and severity != "Semua":
        if severity == "Ada Kerusakan":
            query = query.filter(Inspection.is_normal == False)
        elif severity == "Normal":
            query = query.filter(Inspection.is_normal == True)
        else:
            query = query.filter(Inspection.severity == severity)

    inspections = query.order_by(Inspection.created_at.desc()).all()
    return [_to_response(item) for item in inspections]


@router.get("/summary/dashboard", response_model=DashboardStatsResponse)
def get_dashboard_summary(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Fetch dashboard KPIs dynamically calculated for the active officer."""
    officer_id = _get_active_officer_id(db, authorization)
    if not officer_id:
        return DashboardStatsResponse(
            completed_month=0,
            trend_month="+0%",
            damage_points=0,
            total_inspections=0,
            severe_count=0,
            moderate_count=0,
            minor_count=0,
        )

    base_q = db.query(Inspection).filter(Inspection.officer_id == officer_id)
    total = base_q.count()
    damaged = base_q.filter(Inspection.is_normal == False).count()
    severe = base_q.filter(Inspection.severity == "Tinggi").count()
    moderate = base_q.filter(Inspection.severity == "Sedang").count()
    minor = base_q.filter(Inspection.severity == "Rendah").count()

    return DashboardStatsResponse(
        completed_month=total,
        trend_month="+0%",
        damage_points=damaged,
        total_inspections=total,
        severe_count=severe,
        moderate_count=moderate,
        minor_count=minor,
    )


@router.get("/{inspection_id}", response_model=InspectionResponse)
def get_inspection_detail(inspection_id: str, db: Session = Depends(get_db)):
    """Retrieve detailed information of a specific road inspection."""
    officer_id = _get_active_officer_id(db, authorization)
    query = db.query(Inspection).filter(Inspection.id == inspection_id)
    if officer_id:
        query = query.filter(Inspection.officer_id == officer_id)
    item = query.first()
    if not item:
        raise HTTPException(status_code=404, detail="Inspection not found")
    return _to_response(item)


@router.get("/{inspection_id}/pdf")
def download_inspection_pdf(
    inspection_id: str,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Generate and download official PDF inspection report."""
    item = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Pemeriksaan tidak ditemukan")

    active_officer = (
        db.query(Officer)
        .filter(Officer.is_active == True)
        .order_by(Officer.updated_at.desc())
        .first()
    )

    pdf_buffer = PDFReportService.generate_inspection_pdf(item, officer=active_officer)
    filename = f"Laporan_Inspeksi_{item.id}.pdf"

    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Access-Control-Expose-Headers": "Content-Disposition",
        },
    )


@router.post("", response_model=InspectionResponse)
def create_inspection(
    data: InspectionCreate,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Save new road inspection record tied to the active officer."""
    officer_id = _get_active_officer_id(db, authorization)
    now = datetime.now()
    new_id = (
        data.id
        if data.id
        else f"INSP-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:3].upper()}"
    )

    inspection = Inspection(
        id=new_id,
        officer_id=officer_id,
        road_name=data.road_name,
        district=data.district,
        full_location=data.full_location or data.road_name,
        coordinates=data.coordinates or "-7.2575, 112.7521",
        gps_accuracy=data.gps_accuracy or "± 3m",
        time=now.strftime("%H:%M WIB"),
        date=now.strftime("%d %b %Y"),
        relative_time="Baru saja",
        defect_type=data.defect_type,
        confidence=data.confidence,
        severity=data.severity,
        defect_count=data.defect_count,
        estimated_dimensions=data.estimated_dimensions or "",
        notes=data.notes or "",
        image_path=data.image_path,
        is_normal=data.is_normal,
        bounding_boxes_json=json.dumps([b.model_dump() for b in data.bounding_boxes]),
        recommendation_json=json.dumps(data.recommendation or {}),
        created_at=now,
    )
    db.add(inspection)
    db.commit()
    db.refresh(inspection)

    return _to_response(inspection)


@router.delete("/{inspection_id}")
def delete_inspection(
    inspection_id: str,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Delete an inspection record belonging to the active officer."""
    officer_id = _get_active_officer_id(db, authorization)
    query = db.query(Inspection).filter(Inspection.id == inspection_id)
    if officer_id:
        query = query.filter(Inspection.officer_id == officer_id)
    item = query.first()
    if not item:
        raise HTTPException(status_code=404, detail="Pemeriksaan tidak ditemukan")
    db.delete(item)
    db.commit()
    return {
        "status": "success",
        "message": f"Pemeriksaan {inspection_id} berhasil dihapus",
    }
