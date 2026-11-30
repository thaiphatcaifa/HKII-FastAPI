"""Truy xuất quy tắc gợi ý hành động từ bảng nội bộ (data/advice_rules.json).

Loại buổi suy từ số thứ tự buổi (theo ngày điểm danh của lớp) và tổng số buổi của khóa: buổi 1 là nội quy, buổi
giữa là thi giữa khóa, buổi cuối là thi cuối khóa, buổi ngay trước thi là ôn, còn lại là học thường. Chỉ lấy số
buổi trong bảng giá, không đọc dữ liệu học phí của học viên.
"""
import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from sqlalchemy.orm import Session

from app import crud
from app.models import AttendanceStatus
from app.services.insights import StudentInsight

RULES_FILE = Path(__file__).resolve().parent.parent / "data" / "advice_rules.json"
DEFAULT_SESSIONS = 24
RECENT = 5  # xét các buổi gần nhất của lớp


@lru_cache(maxsize=1)
def load_rules() -> dict:
    return json.loads(RULES_FILE.read_text(encoding="utf-8"))


def session_type(index: int, total: int) -> str:
    middle = math.ceil(total / 2)
    if index == 1:
        return "orientation"
    if index >= total:
        return "final"
    if index == middle:
        return "midterm"
    if index in (middle - 1, total - 1):
        return "review"
    return "regular"


@dataclass
class Match:
    rule_id: str
    text: str
    basis: str  # vì sao chọn quy tắc này
    weight: float


def retrieve(insight: StudentInsight, log: list[tuple[int, AttendanceStatus]], total: int, limit: int = 3) -> list[Match]:
    """log: (số thứ tự buổi, trạng thái) của học viên, cũ -> mới."""
    data = load_rules()
    types, rules = data["session_types"], data["rules"]
    found: dict[str, Match] = {}

    def add(signal: str, kind: str, basis: str, weight: float) -> None:
        for rule in rules:
            if rule["signal"] == signal and rule["session"] in (kind, "any"):
                if rule["id"] not in found or found[rule["id"]].weight < weight:
                    found[rule["id"]] = Match(rule["id"], rule["text"], basis, weight)

    for index, status in log[-RECENT:]:
        signal = {AttendanceStatus.absent: "absent", AttendanceStatus.late: "late"}.get(status)
        if signal:
            kind = session_type(index, total)
            word = "Vắng" if signal == "absent" else "Đi trễ"
            add(signal, kind, f"{word} buổi {index} ({types[kind]['label'].lower()})", 2 + types[kind]["weight"])
    for factor in insight.factors:
        add(factor.code, "any", factor.text, factor.points / 10)
    return sorted(found.values(), key=lambda m: -m.weight)[:limit]


def session_log(db: Session, class_id: int, student_id: int) -> list[tuple[int, AttendanceStatus]]:
    dates = crud.ai_notes.class_session_dates(db, class_id)
    number = {day: i for i, day in enumerate(dates, 1)}
    return [(number[day], status) for day, status in crud.ai_notes.student_attendance(db, class_id, student_id)]


def course_sessions(db: Session, class_id: int) -> int:
    price = crud.tuition.get_price(db, class_id)
    return price.sessions if price else DEFAULT_SESSIONS


def matches_for(db: Session, class_id: int, insight: StudentInsight) -> list[Match]:
    return retrieve(insight, session_log(db, class_id, insight.student_id), course_sessions(db, class_id))
