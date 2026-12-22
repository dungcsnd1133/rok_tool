"""Lop OCR (RapidOCR + onnxruntime) - đọc chữ trên màn hình game.

Đây là nền tảng cho "v2": thay vì dò đúng từng pixel của nút, ta đọc chữ
(và toạ độ của nó) để hiểu ý nghĩa nút đó, không lệ thuộc vị trí/theme.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache

import numpy as np


def normalize_text(s: str) -> str:
    """Chuẩn hoá chữ: bỏ dấu tiếng Việt, viết hoa, bỏ ký tự lạ.

    'Nhận' / 'NHÂN' / 'Nhan' -> 'NHAN'; 'Đọc và nhận tất' -> 'DOC VA NHAN TAT'.
    OCR hay nhầm dấu, nên so sánh không dấu cho bền.
    """
    s = s.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = s.upper()
    s = re.sub(r"[^A-Z0-9 ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


@dataclass
class OCRItem:
    text: str
    norm: str
    score: float
    cx: int
    cy: int
    x: int
    y: int
    w: int
    h: int

    def __str__(self) -> str:
        return f"{self.text!r} @({self.cx},{self.cy}) {self.score:.2f}"


@lru_cache(maxsize=1)
def _engine():
    """Load model OCR một lần (lần đầu ~1s, sau đó dùng lại)."""
    try:
        from rapidocr_onnxruntime import RapidOCR
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "Chưa cài OCR. Chạy: pip install rapidocr-onnxruntime onnxruntime"
        ) from exc
    return RapidOCR()


def read_text(img: np.ndarray, min_score: float = 0.35) -> list[OCRItem]:
    """Trả danh sách chữ nhận dạng được (toạ độ = tâm hộp chữ)."""
    result, _ = _engine()(img)
    items: list[OCRItem] = []
    for box, text, score in (result or []):
        try:
            score = float(score)
        except Exception:
            continue
        if score < min_score or not str(text).strip():
            continue
        xs = [float(p[0]) for p in box]
        ys = [float(p[1]) for p in box]
        x0, y0, x1, y1 = int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))
        items.append(OCRItem(
            text=str(text).strip(),
            norm=normalize_text(str(text)),
            score=score,
            cx=(x0 + x1) // 2, cy=(y0 + y1) // 2,
            x=x0, y=y0, w=max(1, x1 - x0), h=max(1, y1 - y0),
        ))
    return items


def find_text(items: list[OCRItem], *words: str,
              min_score: float = 0.5) -> list[OCRItem]:
    """Tìm các item chứa ít nhất một trong các cụm 'words' (đã normalize)."""
    wanted = [normalize_text(w) for w in words if w]
    hits = []
    for it in items:
        if it.score < min_score:
            continue
        if any(w and w in it.norm for w in wanted):
            hits.append(it)
    return hits
