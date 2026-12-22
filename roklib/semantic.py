"""Ý nghĩa nút bấm đọc từ chữ OCR (không cần template/ảnh mẫu).

Dùng làm fallback khi state lạ (giao diện đổi theme, đổi ngôn ngữ chữ viết...):
thay vì so pixel, ta đọc chữ và chọn nút theo ý nghĩa.
"""
from __future__ import annotations

from .ocr import OCRItem, normalize_text

# Thứ tự ưu tiên (intent, các cụm chữ đã normalize không dấu)
INTENTS: list[tuple[str, list[str]]] = [
    ("mail_claim_all", ["DOC VA NHAN TAT"]),
    ("confirm", ["XAC NHAN"]),
    ("continue", ["TIEP TUC"]),
    ("retry", ["THU LAI"]),
    ("home", ["TRANG CHINH"]),
    ("skip", ["BO QUA"]),
    ("quick_deploy", ["TRIEN KHAI NHANH"]),
    ("start", ["BAT DAU"]),
    ("claim", ["NHAN"]),
    ("close", ["DONG"]),
    ("cancel", ["HUY", "KHONG"]),
    ("go", ["DI"]),
]


def pick_intent(items: list[OCRItem], min_score: float = 0.55) -> tuple[str, OCRItem] | None:
    """Chọn (intent, item) ưu tiên cao nhất có mặt trên màn hình."""
    for intent, phrases in INTENTS:
        normalized = [normalize_text(p) for p in phrases]
        for it in items:
            if it.score < min_score:
                continue
            if any(p and p in it.norm for p in normalized):
                return intent, it
    return None


def ocr_lines(items: list[OCRItem], limit: int = 40) -> list[str]:
    """Danh sách chữ ngắn gọn để đưa thêm vào prompt VLM (kèm tâm hộp chữ)."""
    return [f"{it.text} ({it.cx},{it.cy})" for it in items[:limit]]
