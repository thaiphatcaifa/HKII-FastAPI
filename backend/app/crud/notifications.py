import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Classroom, EmailOutbox, User


def teaching_classes(db: Session) -> list[Classroom]:
    """Các lớp đã phân công giáo viên."""
    return list(db.scalars(select(Classroom).where(Classroom.teacher_id.is_not(None)).order_by(Classroom.code)))


def digest_exists(db: Session, class_id: int, day: dt.date) -> bool:
    query = select(EmailOutbox.id).where(EmailOutbox.class_id == class_id, EmailOutbox.session_date == day)
    return db.scalar(query) is not None


def add_email(db: Session, **fields) -> EmailOutbox:
    email = EmailOutbox(**fields)
    db.add(email)
    db.commit()
    return email


def list_emails(db: Session, teacher_id: int | None, limit: int = 50):
    query = (
        select(EmailOutbox, Classroom.code, User.full_name)
        .join(Classroom, Classroom.id == EmailOutbox.class_id)
        .outerjoin(User, User.id == EmailOutbox.teacher_id)
        .order_by(EmailOutbox.created_at.desc(), EmailOutbox.id.desc())
        .limit(limit)
    )
    if teacher_id is not None:
        query = query.where(EmailOutbox.teacher_id == teacher_id)
    return db.execute(query).all()
