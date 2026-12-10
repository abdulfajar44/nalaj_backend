import io
import os
from datetime import datetime
from PIL import Image as PILImage, ImageDraw, ImageFont, ImageOps
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image as RLImage,
    HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from app.core.config import settings
from app.models.inspection import Inspection
from app.models.officer import Officer


class PDFReportService:
    @staticmethod
    def _parse_lat_lng(coordinates: str | None) -> tuple[str, str] | None:
        if not coordinates or "," not in coordinates:
            return None
        parts = coordinates.split(",")
        if len(parts) < 2:
            return None
        try:
            lat = float(parts[0].strip())
            lng = float(parts[1].strip())
            return f"{lat:.6f}", f"{lng:.6f}"
        except ValueError:
            return None

    @staticmethod
    def _resolve_local_image(image_path: str | None) -> str | None:
        if not image_path:
            return None
        idx = image_path.find("/uploads/")
        if idx != -1:
            filename = image_path[idx + len("/uploads/") :].strip("/")
            candidate = settings.UPLOAD_DIR / filename
            if candidate.exists() and candidate.is_file():
                return str(candidate)
        return None

    @staticmethod
    def generate_inspection_pdf(
        inspection: Inspection, officer: Officer = None
    ) -> io.BytesIO:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=36,
            leftMargin=36,
            topMargin=32,
            bottomMargin=32,
        )

        styles = getSampleStyleSheet()

        header_title_style = ParagraphStyle(
            "HeaderTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            alignment=1,
            textColor=colors.HexColor("#0F172A"),
        )

        subtitle_style = ParagraphStyle(
            "HeaderSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            alignment=1,
            textColor=colors.HexColor("#475569"),
        )

        section_title_style = ParagraphStyle(
            "SectionTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#1E3A8A"),
        )

        body_style = ParagraphStyle(
            "NormalBody",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#1E293B"),
        )

        bold_style = ParagraphStyle(
            "BoldBody",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#0F172A"),
        )

        link_style = ParagraphStyle(
            "LinkBody",
            parent=body_style,
            textColor=colors.HexColor("#1D4ED8"),
        )

        elements = []

        # 1. Neutral & Professional Report Header (No hardcoded government body)
        agency_label = (
            officer.agency.strip()
            if officer and officer.agency and officer.agency.strip()
            else "Sistem Deteksi Kerusakan Jalan (YOLOv8)"
        )
        elements.append(
            Paragraph("LAPORAN HASIL PEMERIKSAAN KERUSAKAN JALAN", header_title_style)
        )
        elements.append(Paragraph(agency_label, subtitle_style))
        elements.append(Spacer(1, 8))
        elements.append(
            HRFlowable(
                width="100%",
                thickness=1.8,
                color=colors.HexColor("#1E3A8A"),
                spaceBefore=2,
                spaceAfter=14,
            )
        )

        # 2. Inspection & Location Table (Single clean source of ID & timestamp)
        elements.append(Paragraph("INFORMASI PEMERIKSAAN & LOKASI", section_title_style))
        elements.append(Spacer(1, 6))

        coord_str = inspection.coordinates or "-"
        acc_str = inspection.gps_accuracy or "-"
        lat_lng = PDFReportService._parse_lat_lng(inspection.coordinates)
        if lat_lng:
            maps_url = (
                f"https://www.google.com/maps/search/?api=1&query={lat_lng[0]},{lat_lng[1]}"
            )
            maps_cell = Paragraph(
                f': {coord_str} ({acc_str})<br/><link href="{maps_url}"><u>Buka Lokasi di Google Maps</u></link>',
                link_style,
            )
        else:
            maps_cell = Paragraph(f": {coord_str} ({acc_str})", body_style)

        survey_time = f"{inspection.date or '-'}, {inspection.time or '-'}"

        data_info = [
            [
                Paragraph("<b>ID Pemeriksaan</b>", body_style),
                Paragraph(f": #{inspection.id}", bold_style),
                Paragraph("<b>Waktu Survei</b>", body_style),
                Paragraph(f": {survey_time}", body_style),
            ],
            [
                Paragraph("<b>Nama Ruas Jalan</b>", body_style),
                Paragraph(f": {inspection.road_name}", bold_style),
                Paragraph("<b>Wilayah</b>", body_style),
                Paragraph(f": {inspection.district}", body_style),
            ],
            [
                Paragraph("<b>Lokasi Lengkap</b>", body_style),
                Paragraph(
                    f": {inspection.full_location or inspection.road_name}",
                    body_style,
                ),
                Paragraph("<b>Koordinat & Peta</b>", body_style),
                maps_cell,
            ],
        ]

        t_info = Table(data_info, colWidths=[95, 165, 95, 165])
        t_info.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                    ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#CBD5E1")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(t_info)
        elements.append(Spacer(1, 14))

        # 3. AI YOLOv8 Analysis Results Block
        elements.append(Paragraph("HASIL DETEKSI MODEL YOLOv8", section_title_style))
        elements.append(Spacer(1, 6))

        sev_color = (
            colors.HexColor("#DC2626")
            if inspection.severity == "Tinggi"
            else (
                colors.HexColor("#D97706")
                if inspection.severity == "Sedang"
                else colors.HexColor("#16A34A")
            )
        )
        conf_label = (
            "Keyakinan Tinggi"
            if inspection.confidence >= 75
            else ("Keyakinan Sedang" if inspection.confidence >= 50 else "Keyakinan Rendah")
        )

        data_ai = [
            [
                Paragraph("<b>Kategori Kerusakan</b>", body_style),
                Paragraph(f": <b>{inspection.defect_type}</b>", bold_style),
                Paragraph("<b>Tingkat Keparahan</b>", body_style),
                Paragraph(
                    f": <b>{inspection.severity}</b>",
                    ParagraphStyle("Sev", parent=bold_style, textColor=sev_color),
                ),
            ],
            [
                Paragraph("<b>Tingkat Keyakinan AI</b>", body_style),
                Paragraph(
                    f": <b>{inspection.confidence:.1f}%</b> ({conf_label})",
                    bold_style,
                ),
                Paragraph("<b>Jumlah Titik</b>", body_style),
                Paragraph(f": {inspection.defect_count}", body_style),
            ],
            [
                Paragraph("<b>Estimasi Dimensi</b>", body_style),
                Paragraph(
                    f": {inspection.estimated_dimensions or '-'}",
                    body_style,
                ),
                Paragraph("<b>Kondisi Jalan</b>", body_style),
                Paragraph(
                    f": {'Normal / Aman' if inspection.is_normal else 'Terdeteksi Kerusakan'}",
                    bold_style,
                ),
            ],
        ]

        t_ai = Table(data_ai, colWidths=[115, 145, 100, 160])
        t_ai.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EFF6FF")),
                    ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#93C5FD")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#BFDBFE")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(t_ai)
        elements.append(Spacer(1, 14))

        # 4. Visual Road Documentation (with bounding boxes drawn from inspection data)
        local_img_path = PDFReportService._resolve_local_image(inspection.image_path)
        if local_img_path:
            try:
                with PILImage.open(local_img_path) as raw_img:
                    transposed = ImageOps.exif_transpose(raw_img)
                    rgb_img = transposed.convert("RGB")
                    w, h = rgb_img.size

                    boxes = inspection.bounding_boxes or []
                    if boxes:
                        draw = ImageDraw.Draw(rgb_img)
                        stroke = max(3, int(min(w, h) * 0.006))
                        font_size = max(14, int(min(w, h) * 0.028))
                        try:
                            font = ImageFont.truetype("arial.ttf", font_size)
                        except Exception:
                            font = ImageFont.load_default()

                        for box in boxes:
                            rect = box.get("rect") or {}
                            bx = float(rect.get("x", 0.0))
                            by = float(rect.get("y", 0.0))
                            bw = float(rect.get("w", 0.0))
                            bh = float(rect.get("h", 0.0))
                            if bw <= 0 or bh <= 0:
                                continue

                            x1 = max(0, int(bx * w))
                            y1 = max(0, int(by * h))
                            x2 = min(w - 1, int((bx + bw) * w))
                            y2 = min(h - 1, int((by + bh) * h))

                            box_color = (245, 158, 11)  # Amber #F59E0B
                            draw.rectangle([x1, y1, x2, y2], outline=box_color, width=stroke)

                            lbl = box.get("label", "Kerusakan")
                            conf = box.get("confidence", 0)
                            tag_text = f"{lbl} ({conf:.1f}%)"
                            text_bbox = draw.textbbox((0, 0), tag_text, font=font)
                            tw = text_bbox[2] - text_bbox[0]
                            th = text_bbox[3] - text_bbox[1]
                            pad_x, pad_y = 8, 4
                            tag_y1 = max(0, y1 - th - pad_y * 2)
                            tag_y2 = tag_y1 + th + pad_y * 2
                            tag_x2 = min(w - 1, x1 + tw + pad_x * 2)
                            draw.rectangle([x1, tag_y1, tag_x2, tag_y2], fill=box_color)
                            draw.text((x1 + pad_x, tag_y1 + pad_y), tag_text, fill=(255, 255, 255), font=font)

                    img_buf = io.BytesIO()
                    rgb_img.save(img_buf, format="JPEG", quality=88)
                    img_buf.seek(0)
                    max_w = 340.0
                    max_h = 200.0
                    scale = min(max_w / w, max_h / h)
                    rl_img = RLImage(img_buf, width=w * scale, height=h * scale)

                elements.append(
                    Paragraph("DOKUMENTASI VISUAL LAPANGAN", section_title_style)
                )
                elements.append(Spacer(1, 6))
                img_table = Table([[rl_img]], colWidths=[520])
                img_table.setStyle(
                    TableStyle(
                        [
                            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                            ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#CBD5E1")),
                            ("TOPPADDING", (0, 0), (-1, -1), 8),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                        ]
                    )
                )
                elements.append(img_table)
                elements.append(Spacer(1, 14))
            except Exception:
                pass

        # 5. Rekomendasi Penanganan (Structured 2-column table, no signature block)
        elements.append(Paragraph("REKOMENDASI PENANGANAN", section_title_style))
        elements.append(Spacer(1, 6))
        rec = getattr(inspection, "recommendation", None) or {}
        if rec and rec.get("tindakan"):
            tindakan = rec.get("tindakan", "-")
            risiko = rec.get("risiko_jika_ditunda", "-")
            luas_ef = rec.get("luas_efektif_persen", 0.0)
            perlu_verif = rec.get("perlu_verifikasi_lapangan", False)
            alasan_list = rec.get("alasan", []) or []

            rec_rows = [
                [
                    Paragraph("<b>Tindakan Disarankan</b>", bold_style),
                    Paragraph(f"<b>{tindakan}</b>", bold_style),
                ],
                [
                    Paragraph("<b>Luas Efektif Kerusakan</b>", bold_style),
                    Paragraph(f"{luas_ef}%", body_style),
                ],
                [
                    Paragraph("<b>Risiko Jika Ditunda</b>", bold_style),
                    Paragraph(risiko, body_style),
                ],
            ]
            if perlu_verif:
                rec_rows.append(
                    [
                        Paragraph("<b>Status Verifikasi</b>", bold_style),
                        Paragraph("Perlu Verifikasi Lapangan (Keyakinan Model Rendah)", body_style),
                    ]
                )
            if alasan_list:
                alasan_html = "<br/>".join(f"• {a}" for a in alasan_list)
                rec_rows.append(
                    [
                        Paragraph("<b>Dasar Analisis</b>", bold_style),
                        Paragraph(alasan_html, body_style),
                    ]
                )

            rec_table = Table(rec_rows, colWidths=[150, 370])
            rec_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
                        ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#EFF6FF")),
                        ("BACKGROUND", (1, 1), (1, -1), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 7),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                        ("LEFTPADDING", (0, 0), (-1, -1), 9),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                    ]
                )
            )
            elements.append(rec_table)
        else:
            empty_table = Table(
                [[Paragraph("Rekomendasi penanganan belum tersedia untuk data inspeksi ini.", body_style)]],
                colWidths=[520],
            )
            empty_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                        ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#CBD5E1")),
                        ("TOPPADDING", (0, 0), (-1, -1), 8),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                        ("LEFTPADDING", (0, 0), (-1, -1), 10),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ]
                )
            )
            elements.append(empty_table)

        doc.build(elements)
        buffer.seek(0)
        return buffer
