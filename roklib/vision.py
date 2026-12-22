"""Template matching helpers (OpenCV)."""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


class TemplateMatcher:
    """Loads small PNG templates once and searches screens for them."""

    def __init__(self, template_dir: str | Path, default_threshold: float = 0.85):
        self.dir = Path(template_dir)
        self.default_threshold = default_threshold
        self._cache: dict[str, np.ndarray] = {}

    # ------------------------------------------------------------------ loading
    def names(self) -> list[str]:
        return sorted(p.stem for p in self.dir.glob("*.png"))

    def get(self, name: str) -> np.ndarray | None:
        if name not in self._cache:
            path = self.dir / f"{name}.png"
            if not path.exists():
                return None
            img = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if img is None:
                return None
            self._cache[name] = img
        return self._cache[name]

    # ------------------------------------------------------------------ search
    @staticmethod
    def _score_map(screen: np.ndarray, tpl: np.ndarray) -> np.ndarray:
        # Match on grayscale to be tolerant to slight colour shifts of the
        # animated city background.
        if screen.shape[0] < tpl.shape[0] or screen.shape[1] < tpl.shape[1]:
            return np.zeros((1, 1), dtype=np.float32)
        g_screen = screen if screen.ndim == 2 else cv2.cvtColor(screen, cv2.COLOR_BGR2GRAY)
        g_tpl = cv2.cvtColor(tpl, cv2.COLOR_BGR2GRAY)
        return cv2.matchTemplate(g_screen, g_tpl, cv2.TM_CCOEFF_NORMED)

    def find(self, screen: np.ndarray, name: str,
             threshold: float | None = None) -> "Match | None":
        """Best match for one template, or None below the threshold."""
        tpl = self.get(name)
        if tpl is None:
            return None
        th = self.default_threshold if threshold is None else threshold
        res = self._score_map(screen, tpl)
        _, mx, _, loc = cv2.minMaxLoc(res)
        if mx < th:
            return None
        return Match(name, loc[0] + tpl.shape[1] // 2, loc[1] + tpl.shape[0] // 2,
                     float(mx), (loc[0], loc[1], tpl.shape[1], tpl.shape[0]))

    def find_all(self, screen: np.ndarray, name: str,
                 threshold: float | None = None) -> list["Match"]:
        """All non-overlapping matches of one template, best first."""
        tpl = self.get(name)
        if tpl is None:
            return []
        th = self.default_threshold if threshold is None else threshold
        res = self._score_map(screen, tpl).copy()
        h, w = tpl.shape[:2]
        matches: list[Match] = []
        while True:
            _, mx, _, loc = cv2.minMaxLoc(res)
            if mx < th:
                break
            x, y = loc
            matches.append(Match(name, x + w // 2, y + h // 2, float(mx), (x, y, w, h)))
            # Blank this peak so the same object is not reported twice.
            x0, y0 = max(0, x - w // 2), max(0, y - h // 2)
            x1, y1 = min(res.shape[1], x + w // 2 + 1), min(res.shape[0], y + h // 2 + 1)
            res[y0:y1, x0:x1] = -1.0
            if len(matches) > 30:
                break
        return matches

    def score(self, screen: np.ndarray, name: str) -> float:
        tpl = self.get(name)
        if tpl is None:
            return 0.0
        res = self._score_map(screen, tpl)
        return float(res.max()) if res.size else 0.0

    def best(self, screen: np.ndarray, candidates: list[str]) -> tuple[str | None, float]:
        best_name, best_score = None, 0.0
        for name in candidates:
            sc = self.score(screen, name)
            if sc > best_score:
                best_name, best_score = name, sc
        return best_name, best_score


class Match:
    __slots__ = ("name", "x", "y", "score", "rect")

    def __init__(self, name: str, x: int, y: int, score: float,
                 rect: tuple[int, int, int, int]):
        self.name = name
        self.x = int(x)
        self.y = int(y)
        self.score = float(score)
        self.rect = rect

    def __repr__(self) -> str:
        return f"Match({self.name!r}, x={self.x}, y={self.y}, score={self.score:.2f})"


def save_png(img: np.ndarray, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        raise RuntimeError("khong encode duoc anh PNG")
    path.write_bytes(buf.tobytes())


def annotate(screen: np.ndarray, matches: list[Match]) -> np.ndarray:
    """Return a copy of the screen with match rectangles drawn on it."""
    out = screen.copy()
    for m in matches:
        x, y, w, h = m.rect
        cv2.rectangle(out, (x, y), (x + w, y + h), (0, 0, 255), 2)
        cv2.putText(out, f"{m.name} {m.score:.2f}", (x, max(12, y - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
    return out
