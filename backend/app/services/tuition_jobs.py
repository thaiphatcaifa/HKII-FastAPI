"""Việc chạy nền của học phí: tự đánh dấu quá hạn và đối soát thông báo tiền về.

Đánh dấu quá hạn được gọi bằng BackgroundTasks sau các request xem học phí, một lần khi khởi động, và
mỗi sáng theo giờ Việt Nam cùng với đối soát (services/scheduler.py). Có giới hạn tần suất
(overdue_refresh_seconds) cho lượt gọi theo request để không quét CSDL liên tục.
"""
import datetime as dt
import logging
import re
import threading
import time
from decimal import Decimal

from sqlalchemy.orm import Session

from app import crud
from app.config import settings
from app.db import SessionLocal
from app.models import TuitionStatus

logger = logging.getLogger("hkii.jobs")

# Mã trong nội dung chuyển khoản, ví dụ "HP12" hoặc "hp 12 hoc phi"
TRANSFER_CODE = re.compile(r"(?<![A-Z0-9])HP\s*(\d{1,9})(?!\d)", re.IGNORECASE)

_lock = threading.Lock()
_last_run: float | None = None


def reset_throttle() -> None:
    """Dùng trong test: cho phép chạy lại ngay."""
    global _last_run
    with _lock:
        _last_run = None


def match_notice(db: Session, notice) -> str:
    """Khớp một thông báo tiền về với khoản học phí theo mã và đúng số tiền; đúng thì ghi nhận đã đóng."""
    found = TRANSFER_CODE.search(notice.content)
    record = crud.tuition.get_record(db, int(found.group(1))) if found else None
    if record is None:
        result = "not_found"
    elif record.status == TuitionStatus.paid:
        result = "already_paid"
    elif Decimal(record.amount) != Decimal(notice.amount):
        result = "wrong_amount"
    else:
        crud.tuition.mark_paid(db, record)
        result = "matched"
    crud.tuition.close_notice(db, notice, result, record.id if record else None)
    return result


def reconcile(db: Session, today: dt.date) -> dict:
    """Đối soát các thông báo chưa xử lý rồi đánh dấu quá hạn các khoản còn nợ."""
    results = [match_notice(db, n) for n in crud.tuition.pending_notices(db)]
    overdue = crud.tuition.mark_overdue(db, today)
    summary = {"processed": len(results), "paid": results.count("matched"), "overdue": overdue}
    logger.info("Đối soát học phí: %(processed)d thông báo, %(paid)d khoản đã đóng, %(overdue)d quá hạn", summary)
    return summary


def run_daily_reconcile(today: dt.date) -> dict:
    with SessionLocal() as db:
        return reconcile(db, today)


def refresh_overdue(force: bool = False) -> int | None:
    """Đánh dấu quá hạn các khoản chưa đóng có hạn trước hôm nay.

    Trả về số khoản đã cập nhật, hoặc None nếu bị bỏ qua (tắt tính năng / vừa chạy gần đây / lỗi).
    """
    global _last_run
    if not settings.auto_overdue_enabled and not force:
        return None
    with _lock:
        now = time.monotonic()
        if not force and _last_run is not None and now - _last_run < settings.overdue_refresh_seconds:
            return None
        _last_run = now
    try:
        with SessionLocal() as db:
            updated = crud.tuition.mark_overdue(db, dt.date.today())
    except Exception:  # việc nền không được làm hỏng request chính
        logger.exception("Không tự đánh dấu quá hạn được")
        return None
    if updated:
        logger.info("Tự động đánh dấu quá hạn %d khoản học phí", updated)
    return updated
