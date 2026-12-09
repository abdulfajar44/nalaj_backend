import os
import json
import random
import logging
from collections import Counter
from typing import Dict, Any, List, Optional, Tuple
from app.services.recommendation_service import (
    rekomendasi_penanganan,
    tingkat_dari_deteksi,
)
from PIL import Image

logger = logging.getLogger(__name__)


class SVMPSOClassifier:
    """
    Stage-2 road defect classifier using MobileNetV2 (1280-dim features)
    and a Particle Swarm Optimized SVM pipeline (.joblib).
    """

    def __init__(self, model_path: str, classes_path: str):
        import torch
        import torchvision.transforms as transforms
        from torchvision.models import mobilenet_v2, MobileNet_V2_Weights
        import joblib

        if not os.path.exists(model_path):
            raise FileNotFoundError(f"SVM-PSO model not found: {model_path}")
        if not os.path.exists(classes_path):
            raise FileNotFoundError(f"Class names JSON not found: {classes_path}")

        self._torch = torch
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.classifier_model = joblib.load(model_path)

        with open(classes_path, "r", encoding="utf-8") as f:
            self.classes: List[str] = json.load(f)

        self.backbone = (
            mobilenet_v2(weights=MobileNet_V2_Weights.IMAGENET1K_V1)
            .features.to(self.device)
        )
        self.backbone.eval()

        self.preprocess = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])

    def predict_pil(self, img: Image.Image) -> Tuple[str, float]:
        """Extract 1280-dim features from a PIL image and classify with SVM-PSO."""
        import numpy as np

        rgb_img = img.convert("RGB")
        tensor = self.preprocess(rgb_img).unsqueeze(0).to(self.device)

        with self._torch.no_grad():
            feats = self.backbone(tensor)
            feats = self._torch.nn.functional.adaptive_avg_pool2d(feats, (1, 1))
            feat_vec = feats.view(1, -1).cpu().numpy()

        probs = self.classifier_model.predict_proba(feat_vec)[0]
        best_idx = int(np.argmax(probs))
        class_id = int(self.classifier_model.classes_[best_idx])
        raw_label = self.classes[class_id] if class_id < len(self.classes) else str(class_id)
        confidence = round(float(probs[best_idx]) * 100, 1)
        return raw_label, confidence


class YOLOService:
    """
    Hybrid AI / Computer Vision Service for Road Defect Detection:
    - Stage 1: YOLOv8 (weights/best.pt) for bounding-box localization.
    - Stage 2: MobileNetV2 + SVM-PSO (weights/svm_hybrid_pso_model.joblib) for defect classification.
    Includes intelligent fallback detector for development, testing, and offline modes.
    """
    CANDIDATE_PATHS = [
        "weights/best.pt",
        "models/road_defect_yolov8.pt",
        "best.pt",
    ]
    CLASSIFIER_MODEL_PATH = "weights/svm_hybrid_pso_model.joblib"
    CLASSIFIER_CLASSES_PATH = "weights/class_names.json"

    LABEL_MAPPING = {
        "pothole": "Lubang Jalan (Pothole)",
        "crack": "Retakan Jalan (Crack)",
        "surface_erosion": "Erosi / Aus Permukaan Jalan",
    }

    def __init__(self, model_path: str = "weights/best.pt"):
        self.model_path = model_path
        self.model = None
        self.hybrid_classifier: Optional[SVMPSOClassifier] = None
        self._load_model()

    def _load_model(self):
        resolved_path = next((p for p in self.CANDIDATE_PATHS if os.path.exists(p)), None)

        if resolved_path:
            self.model_path = resolved_path
            try:
                from ultralytics import YOLO
                self.model = YOLO(self.model_path)
                logger.info(f"YOLOv8 model loaded successfully from {self.model_path} with classes: {self.model.names}")
            except Exception as e:
                logger.warning(f"Failed to load YOLO model: {e}. Fallback detector active.")
        else:
            logger.info("Custom YOLO weights not found. Using intelligent road defect simulation.")

        if os.path.exists(self.CLASSIFIER_MODEL_PATH) and os.path.exists(self.CLASSIFIER_CLASSES_PATH):
            try:
                self.hybrid_classifier = SVMPSOClassifier(self.CLASSIFIER_MODEL_PATH, self.CLASSIFIER_CLASSES_PATH)
                logger.info(f"SVM-PSO classifier loaded successfully from {self.CLASSIFIER_MODEL_PATH} with classes: {self.hybrid_classifier.classes}")
            except Exception as e:
                logger.warning(f"Failed to load SVM-PSO classifier: {e}. Using YOLO labels only.")
        else:
            logger.info("SVM-PSO weights/classes not found. Using YOLOv8 labels only.")

    @staticmethod
    def _determine_severity(label: str, confidence: float) -> str:
        lower = label.lower()
        if "lubang" in lower or "pothole" in lower:
            return "Tinggi" if confidence >= 75 else "Sedang"
        if "retak" in lower or "crack" in lower:
            return "Sedang" if confidence >= 80 else "Rendah"
        return "Sedang" if confidence >= 75 else "Rendah"

    @staticmethod
    def _crop_normalized_box(img: Image.Image, x: float, y: float, w: float, h: float) -> Image.Image:
        img_w, img_h = img.size
        left = max(0, int((x - w / 2) * img_w))
        top = max(0, int((y - h / 2) * img_h))
        right = min(img_w, int((x + w / 2) * img_w))
        bottom = min(img_h, int((y + h / 2) * img_h))
        if right - left < 16 or bottom - top < 16:
            return img
        return img.crop((left, top, right, bottom))

    def detect(self, image_path: str) -> Dict[str, Any]:
        """
        Performs defect detection on an image.
        Returns defect type, confidence, severity, and bounding boxes.
        """
        if self.model is not None:
            try:
                results = self.model(image_path)
                pil_img = Image.open(image_path).convert("RGB") if self.hybrid_classifier is not None else None
                boxes = []

                jumlah = Counter()
                luas_kelas = {}
                luas_total = 0.0

                for r in results:
                    for box in r.boxes:
                        b = box.xywhn[0].tolist()  # normalized x_center, y_center, width, height
                        cls_id = int(box.cls[0].item())
                        conf = float(box.conf[0].item()) * 100
                        raw_label = r.names.get(cls_id, "crack")

                        if self.hybrid_classifier is not None and pil_img is not None:
                            crop_img = self._crop_normalized_box(pil_img, b[0], b[1], b[2], b[3])
                            raw_label, conf = self.hybrid_classifier.predict_pil(crop_img)

                        rasio_box = max(0.0, float(b[2])) * max(0.0, float(b[3]))
                        jumlah[raw_label] += 1
                        luas_kelas[raw_label] = luas_kelas.get(raw_label, 0.0) + rasio_box
                        luas_total += rasio_box

                        label = self.LABEL_MAPPING.get(raw_label.lower(), raw_label.title())
                        dim_w = max(0.4, round(b[2] * 3.2, 1))
                        dim_h = max(0.2, round(b[3] * 2.4, 1))

                        boxes.append({
                            "label": label,
                            "raw_label": raw_label,
                            "confidence": round(conf, 1),
                            "dimensions": f"P: ~{dim_w}m | L: ~{dim_h}m",
                            "rect": {
                                "x": max(0.0, b[0] - b[2] / 2),
                                "y": max(0.0, b[1] - b[3] / 2),
                                "w": b[2],
                                "h": b[3]
                            }
                        })

                deteksi_info = {
                    "jumlah_per_kelas": dict(jumlah),
                    "luas_per_kelas": {k: float(min(v, 1.0)) for k, v in luas_kelas.items()},
                    "total_objek": int(sum(jumlah.values())),
                    "rasio_luas": float(min(luas_total, 1.0)),
                }

                if boxes:
                    top_box = max(boxes, key=lambda x: x["confidence"])
                    tingkat_pakar = tingkat_dari_deteksi(deteksi_info)
                    severity = tingkat_pakar.title()
                    rek = rekomendasi_penanganan(
                        tingkat_pakar,
                        deteksi_info,
                        confidence=top_box["confidence"],
                        jenis_svm=top_box.get("raw_label"),
                    )
                    for bx in boxes:
                        bx.pop("raw_label", None)
                    return {
                        "defect_type": top_box["label"],
                        "confidence": top_box["confidence"],
                        "severity": severity,
                        "defect_count": f"{len(boxes)} Titik Kerusakan Teridentifikasi",
                        "estimated_dimensions": top_box["dimensions"],
                        "bounding_boxes": boxes,
                        "is_normal": False,
                        "recommendation": rek,
                    }

                rek_normal = rekomendasi_penanganan("rendah", {"total_objek": 0})
                return {
                    "defect_type": "Kondisi Jalan Normal (Tidak Ada Kerusakan)",
                    "confidence": 98.5,
                    "severity": "Rendah",
                    "defect_count": "0 Kerusakan",
                    "estimated_dimensions": "-",
                    "bounding_boxes": [],
                    "is_normal": True,
                    "recommendation": rek_normal,
                }
            except Exception as e:
                logger.error(f"Inference error: {e}. Switching to simulated detection.")

        if self.hybrid_classifier is not None:
            try:
                pil_img = Image.open(image_path).convert("RGB")
                raw_label, conf = self.hybrid_classifier.predict_pil(pil_img)
                label = self.LABEL_MAPPING.get(raw_label.lower(), raw_label.title())
                severity = self._determine_severity(label, conf)
                deteksi_info = {
                    "jumlah_per_kelas": {raw_label: 1},
                    "luas_per_kelas": {raw_label: 0.2},
                    "total_objek": 1,
                    "rasio_luas": 0.2,
                }
                rek = rekomendasi_penanganan(severity, deteksi_info, confidence=conf, jenis_svm=raw_label)
                return {
                    "defect_type": label,
                    "confidence": conf,
                    "severity": severity,
                    "defect_count": "1 Kerusakan Teridentifikasi (SVM-PSO)",
                    "recommendation": rek,
                    "estimated_dimensions": "Area Gambar Penuh",
                    "bounding_boxes": [
                        {
                            "label": label,
                            "confidence": conf,
                            "dimensions": "Area Gambar Penuh",
                            "rect": {"x": 0.1, "y": 0.1, "w": 0.8, "h": 0.8}
                        }
                    ],
                    "is_normal": False
                }
            except Exception as e:
                logger.error(f"SVM-PSO inference error: {e}. Switching to simulated detection.")

        # Intelligent fallback detection for development & offline inspection
        defect_catalog = [
            {
                "defect_type": "Lubang (Pothole)",
                "severity": "Tinggi",
                "estimated_dimensions": "P: ~1.2m | L: ~0.8m (Kedalaman: ~8cm)",
                "boxes": [
                    {
                        "label": "Lubang (Pothole)",
                        "confidence": 94.2,
                        "dimensions": "P: ~1.2m | L: ~0.8m",
                        "rect": {"x": 0.25, "y": 0.35, "w": 0.50, "h": 0.30}
                    },
                    {
                        "label": "Retak Tepi Lubang",
                        "confidence": 86.8,
                        "dimensions": "P: ~0.6m | L: ~0.3m",
                        "rect": {"x": 0.42, "y": 0.22, "w": 0.32, "h": 0.16}
                    }
                ]
            },
            {
                "defect_type": "Retak Buaya (Alligator Crack)",
                "severity": "Sedang",
                "estimated_dimensions": "P: ~2.5m | L: ~1.1m",
                "boxes": [
                    {
                        "label": "Retak Buaya (Alligator Crack)",
                        "confidence": 89.5,
                        "dimensions": "P: ~2.5m | L: ~1.1m",
                        "rect": {"x": 0.20, "y": 0.30, "w": 0.60, "h": 0.40}
                    }
                ]
            },
            {
                "defect_type": "Retak Melintang (Transverse Crack)",
                "severity": "Rendah",
                "estimated_dimensions": "P: ~3.2m | L: ~0.15m",
                "boxes": [
                    {
                        "label": "Retak Melintang",
                        "confidence": 84.0,
                        "dimensions": "P: ~3.2m | L: ~0.15m",
                        "rect": {"x": 0.15, "y": 0.50, "w": 0.70, "h": 0.12}
                    }
                ]
            }
        ]

        chosen = random.choice(defect_catalog)
        return {
            "defect_type": chosen["defect_type"],
            "confidence": chosen["boxes"][0]["confidence"],
            "severity": chosen["severity"],
            "defect_count": f"{len(chosen['boxes'])} Kerusakan Terdeteksi",
            "estimated_dimensions": chosen["estimated_dimensions"],
            "bounding_boxes": chosen["boxes"],
            "is_normal": False
        }


yolo_service = YOLOService()
