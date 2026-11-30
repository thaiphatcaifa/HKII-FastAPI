"""Đề, tiêu chí và thang band cho IELTS Writing Task 2.

Bản công khai nằm ở data/writing_task2.json. Nếu máy có thêm data/writing_task2.local.json (không đưa lên git) thì
các mục trong đó ghi đè bản công khai, để dùng tiêu chí và đề riêng mà không phải sửa mã.
"""
import json
from pathlib import Path

from app.config import settings

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PUBLIC_FILE = DATA_DIR / "writing_task2.json"
LOCAL_FILE = DATA_DIR / "writing_task2.local.json"


def load() -> dict:
    data = json.loads(PUBLIC_FILE.read_text(encoding="utf-8"))
    if settings.writing_local_override and LOCAL_FILE.exists():
        data.update(json.loads(LOCAL_FILE.read_text(encoding="utf-8")))
    return data


def find_prompt(prompt_id: str) -> dict | None:
    """Đề theo mã, kèm tiêu chí và số từ tối thiểu dùng để chấm."""
    data = load()
    for prompt in data["prompts"]:
        if prompt["id"] == prompt_id:
            shared = {k: data[k] for k in ("min_words", "criteria", "descriptors", "rules")}
            return {**prompt, **shared}
    return None
