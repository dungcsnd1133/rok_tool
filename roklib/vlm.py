"""VLM planner + bộ nhớ đệm quyết định (v2).

- `VLMPlanner`: gửi ảnh chụp màn hình cho một endpoint OpenAI-compatible có
  hỗ trợ ảnh (VD: gpt-4.1, gemini-..., qwen-vl..., ...) và nhận về một hành
  động JSON (tap / swipe / wait / done).  Không dùng template => không lệ thuộc
  giao diện, ngôn ngữ hay độ phân giải.
- `DecisionCache`: sau khi VLM ra quyết định cho một màn hình lạ, lưu lại
  "dấu vân tay" ảnh (dHash 64-bit) + hành động.  Lần sau gặp lại đúng màn
  hình đó, bot bấm luôn không cần gọi VLM (tiết kiệm chi phí/độ trễ).
"""
from __future__ import annotations

import base64
import json
import os
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import cv2
import numpy as np


class PlannerError(RuntimeError):
    pass


@dataclass
class Action:
    action: str = "wait"          # tap | swipe | wait | done
    x: int = 0
    y: int = 0
    x2: int = 0
    y2: int = 0
    reason: str = ""
    ms: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Action":
        return cls(
            action=str(d.get("action", "wait")),
            x=int(d.get("x", 0) or 0), y=int(d.get("y", 0) or 0),
            x2=int(d.get("x2", 0) or 0), y2=int(d.get("y2", 0) or 0),
            reason=str(d.get("reason", ""))[:300],
            ms=int(d.get("ms", 0) or 0),
        )


def parse_action(content: str) -> Action:
    """Bóc JSON hành động từ câu trả lời của VLM (kể cả khi có ```json ...```)."""
    if not content:
        return Action("wait", reason="empty response")
    text = content.strip()
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return Action("wait", reason=text[:200])
    try:
        d = json.loads(m.group(0))
    except Exception:
        return Action("wait", reason="invalid json: " + text[:200])
    if not isinstance(d, dict):
        return Action("wait", reason="not an object")
    act = str(d.get("action", "wait")).lower()
    if act not in ("tap", "swipe", "wait", "done"):
        act = "wait"
    return Action.from_dict({**d, "action": act})


SYSTEM_PROMPT = """Bạn là bộ điều khiển một trò chơi Android (Rise of Kingdoms) đang chạy trong giả lập MuMu.
Bạn nhìn thấy ảnh chụp màn hình hiện tại. Hãy quyết định MỘT hành động kế tiếp để tiến gần mục tiêu của người dùng.

Mục tiêu: {goal}

Quy tắc:
- Chỉ dùng toạ độ tính theo pixel của chính ảnh bạn nhìn thấy (ảnh 1280x720).
- Trả lời DUY NHẤT một JSON object, không viết gì thêm ngoài JSON:
  {{"action": "tap"|"swipe"|"wait"|"done", "x": <int>, "y": <int>, "x2": <int>, "y2": <int>, "reason": "<ngắn>"}}
- "tap": chạm vào (x,y); "swipe": kéo từ (x,y) đến (x2,y2); "wait": chờ animation (ms).
- "done": mục tiêu đã xong.
- KHÔNG BAO GIỜ bấm mua, nạp tiền, tiêu ngọc/gem hay xác nhận giao dịch. Nếu chỉ có nút như vậy, hãy chọn "wait".
- Nếu màn hình là trận đánh/đang chờ, hãy "wait" thay vì bấm bừa.
"""


class VLMPlanner:
    """Planner gọi API chat/completions OpenAI-compatible có ảnh.

    Cấu hình qua biến môi trường (khuyến nghị) hoặc tham số:
      ROK_VLM_API_KEY, ROK_VLM_MODEL, ROK_VLM_BASE_URL (mặc định OpenAI).
    """

    def __init__(self, model: str | None = None, base_url: str | None = None,
                 api_key: str | None = None, timeout: float = 90.0):
        try:
            import requests  # noqa: F401
        except Exception as exc:  # pragma: no cover
            raise PlannerError("can cai requests: pip install requests") from exc
        self.model = model or os.environ.get("ROK_VLM_MODEL", "")
        self.base_url = (base_url or os.environ.get("ROK_VLM_BASE_URL")
                         or "https://api.openai.com/v1").rstrip("/")
        self.api_key = api_key or os.environ.get("ROK_VLM_API_KEY", "")
        self.timeout = float(timeout)
        if not self.model or not self.api_key:
            raise PlannerError(
                "Chua cau hinh VLM. Dat bien moi truong ROK_VLM_API_KEY, "
                "ROK_VLM_MODEL (va neu can ROK_VLM_BASE_URL)."
            )
        self.calls = 0

    def decide(self, img: np.ndarray, goal: str, history: list[str] | None = None,
               ocr_lines: list[str] | None = None) -> Action:
        import requests

        ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not ok:
            raise PlannerError("khong encode duoc anh")
        b64 = base64.b64encode(buf.tobytes()).decode("ascii")
        sys_text = SYSTEM_PROMPT.format(goal=goal)
        user_parts: list[dict] = []
        if history:
            user_parts.append({
                "type": "text",
                "text": "Lịch sử hành động gần đây:\n" + "\n".join(history[-8:]),
            })
        if ocr_lines:
            user_parts.append({
                "type": "text",
                "text": "Chữ OCR được (kèm tâm hộp chữ) — có thể tham khảo:\n"
                        + "\n".join(ocr_lines[:40]),
            })
        user_parts.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
        })
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": sys_text},
                {"role": "user", "content": user_parts},
            ],
            "temperature": 0.1,
            "max_tokens": 300,
        }
        headers = {"Authorization": f"Bearer {self.api_key}",
                   "Content-Type": "application/json"}
        url = self.base_url + "/chat/completions"
        try:
            r = requests.post(url, json=payload, headers=headers, timeout=self.timeout)
        except Exception as exc:
            raise PlannerError(f"VLM request loi: {exc}") from exc
        if r.status_code >= 400:
            raise PlannerError(f"VLM HTTP {r.status_code}: {r.text[:300]}")
        try:
            content = r.json()["choices"][0]["message"]["content"]
        except Exception as exc:
            raise PlannerError(f"VLM response la: {r.text[:300]}") from exc
        if isinstance(content, list):  # một số API trả list parts
            content = "".join(p.get("text", "") for p in content
                              if isinstance(p, dict))
        self.calls += 1
        act = parse_action(str(content))
        act.reason = (act.reason or "").strip()[:300]
        return act


# --------------------------------------------------------------------------- cache
def dhash(img: np.ndarray) -> int:
    """Perceptual hash 64-bit (bền với nén ảnh/nhiễu nhẹ)."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    small = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
    bits = (small[:, 1:] > small[:, :-1]).flatten()
    value = 0
    for b in bits:
        value = (value << 1) | int(bool(b))
    return int(value)


def hamming(a: int, b: int) -> int:
    return bin(int(a) ^ int(b)).count("1")


class DecisionCache:
    """Lưu cặp (dHash màn hình + mục tiêu) -> Action đã được VLM chấp thuận."""

    def __init__(self, path: str | Path, max_distance: int = 6):
        self.path = Path(path)
        self.max_distance = max_distance
        self.items: list[dict] = []
        try:
            if self.path.exists():
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.items = data
        except Exception:
            self.items = []

    def lookup(self, img: np.ndarray, goal: str) -> Action | None:
        h = dhash(img)
        best = None
        for it in self.items:
            if it.get("goal") != goal:
                continue
            dist = hamming(h, int(it.get("hash", 0)))
            if dist <= self.max_distance and (best is None or dist < best[0]):
                best = (dist, it)
        if best is None:
            return None
        return Action.from_dict(best[1].get("action", {}))

    def store(self, img: np.ndarray, goal: str, action: Action) -> None:
        if action.action == "wait":
            return
        h = dhash(img)
        for it in self.items:
            if it.get("goal") == goal and hamming(h, int(it.get("hash", 0))) <= self.max_distance:
                it.update({"hash": h, "action": action.to_dict(),
                           "created": time.time(), "hits": int(it.get("hits", 0)) + 1})
                break
        else:
            self.items.append({"hash": h, "goal": goal,
                               "action": action.to_dict(), "created": time.time(),
                               "hits": 1})
        self.save()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.items, ensure_ascii=False, indent=1),
                             encoding="utf-8")
