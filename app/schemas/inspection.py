from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel

class BoundingBoxItem(BaseModel):
    label: str
    confidence: float
    dimensions: Optional[str] = None
    rect: Dict[str, float]  # {'x': float, 'y': float, 'w': float, 'h': float}

class InspectionCreate(BaseModel):
    id: Optional[str] = None
    road_name: str
    district: str
    full_location: Optional[str] = None
    coordinates: Optional[str] = None
    gps_accuracy: Optional[str] = "± 3m"
    defect_type: str
    confidence: float
    severity: str = "Sedang"
    defect_count: str = "1 Kerusakan"
    estimated_dimensions: Optional[str] = ""
    notes: Optional[str] = ""
    image_path: str
    is_normal: bool = False
    bounding_boxes: List[BoundingBoxItem] = []
    recommendation: Optional[Dict[str, Any]] = None

    class Config:
        populate_by_name = True
        extra = "allow"

class InspectionResponse(BaseModel):
    id: str
    road_name: str
    district: str
    full_location: Optional[str] = None
    coordinates: Optional[str] = None
    gps_accuracy: Optional[str] = None
    time: Optional[str] = None
    date: Optional[str] = None
    relative_time: Optional[str] = "Baru saja"
    defect_type: str
    confidence: float
    severity: str
    defect_count: str
    estimated_dimensions: Optional[str] = None
    notes: Optional[str] = None
    image_path: str
    is_normal: bool = False
    bounding_boxes: List[BoundingBoxItem] = []
    recommendation: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class DashboardStatsResponse(BaseModel):
    completed_month: int = 48
    trend_month: str = "+12%"
    damage_points: int = 114
    total_inspections: int = 0
    severe_count: int = 0
    moderate_count: int = 0
    minor_count: int = 0
