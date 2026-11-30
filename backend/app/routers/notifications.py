import datetime as dt
import logging

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import crud
from app.clock import today_vn
from app.db import get_db
from app.deps import require_roles
from app.models import Role, User
from app.schemas import DigestRunOut, EmailOut
from app.services import teacher_digest

router = APIRouter(prefix="/notifications", tags=["notifications"])
admin_only = require_roles(Role.admin)
staff = require_roles(Role.admin, Role.teacher)
logger = logging.getLogger("hkii.digest")


@router.post("/teacher-digest", response_model=DigestRunOut)
def run_teacher_digest(session_date: dt.date | None = None, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    """Quét ngay cho một ngày dạy (mặc định hôm qua theo giờ Việt Nam), giống việc 07:00."""
    day = session_date or today_vn() - dt.timedelta(days=1)
    logger.info("Admin %s chạy quét email cho buổi %s", admin.username, day)
    return teacher_digest.run_digest(db, day)


@router.get("/emails", response_model=list[EmailOut])
def list_emails(db: Session = Depends(get_db), user: User = Depends(staff)):
    """Admin xem mọi email, giáo viên chỉ xem email gửi cho mình."""
    rows = crud.notifications.list_emails(db, None if user.role == Role.admin else user.id)
    return [
        EmailOut(
            id=e.id,
            class_id=e.class_id,
            class_code=code,
            teacher_name=teacher,
            to_email=e.to_email,
            session_date=e.session_date,
            subject=e.subject,
            body=e.body,
            status=e.status,
            error=e.error,
            created_at=e.created_at,
        )
        for e, code, teacher in rows
    ]
