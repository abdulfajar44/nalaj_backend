import json
from datetime import datetime
from sqlalchemy import Column, String, Float, Boolean, Text, DateTime
from app.core.database import Base

class Inspection(Base):
    __tablename__ = "inspections"

    id = Column(String, primary_key=True, index=True)
    officer_id = Column(String, nullable=True, index=True)
    road_name = Column(String, nullable=False)
    district = Column(String, nullable=False)
    full_location = Column(String, nullable=True)
    coordinates = Column(String, nullable=True)
    gps_accuracy = Column(String, default="± 3m")
    time = Column(String, nullable=True)
    date = Column(String, nullable=True)
    relative_time = Column(String, default="Baru saja")
    defect_type = Column(String, nullable=False)
    confidence = Column(Float, nullable=False)
    severity = Column(String, default="Sedang")
    defect_count = Column(String, default="1 Kerusakan")
    estimated_dimensions = Column(String, default="")
    notes = Column(Text, default="")
    image_path = Column(String, nullable=False)
    is_normal = Column(Boolean, default=False)
    bounding_boxes_json = Column(Text, default="[]")
    recommendation_json = Column(Text, default="{}")
    created_at = Column(DateTime, default=datetime.utcnow)

    @property
    def bounding_boxes(self):
        try:
            return json.loads(self.bounding_boxes_json)
        except Exception:
            return []

    @bounding_boxes.setter
    def bounding_boxes(self, value):
        self.bounding_boxes_json = json.dumps(value)

    @property
    def recommendation(self):
        try:
            data = json.loads(self.recommendation_json or "{}")
            return data if data else None
        except Exception:
            return None

    @recommendation.setter
    def recommendation(self, value):
        self.recommendation_json = json.dumps(value or {})
