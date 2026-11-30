"""Email gợi ý hành động cho giáo viên: 07:00 (giờ Việt Nam) ngày hôm sau mỗi buổi dạy.

Lịch dạy đọc từ chữ dạng "T2-T4 18:00" (dấu "-" là liệt kê ngày). Với mỗi lớp có buổi hôm qua, soạn email liệt
kê học viên rủi ro trung bình, cao và việc nên làm lấy từ bảng quy tắc nội bộ (không gọi AI, không gửi tên học
viên ra ngoài). Có SMTP thì gửi thật, không thì ghi vào hộp thư đi để demo.
"""
import datetime as dt
import logging
import re
import smtplib
import ssl
from email.message import EmailMessage

from sqlalchemy.orm import Session

from app import crud
from app.config import settings
from app.db import SessionLocal
from app.services import advice_rules, insights, insights_ai

logger = logging.getLogger("hkii.digest")


def schedule_weekdays(schedule: str | None) -> set[int]:
    """Thứ theo date.weekday(): 0 là Thứ Hai, 6 là Chủ nhật."""
    return {int(day) - 2 if day else 6 for day in re.findall(r"CN|T\s*([2-7])", (schedule or "").upper())}


def compose(db: Session, classroom, teacher_name: str, day: dt.date) -> tuple[str, str] | None:
    """(tiêu đề, nội dung); None khi không có học viên nào cần chú ý."""
    concerning = [s for s in insights.assess_class(db, classroom.id) if s.enough_data and s.level != "low"]
    if not concerning:
        return None
    lines = [
        f"Chào thầy cô {teacher_name},",
        "",
        f"Lớp {classroom.code} ({classroom.name}) có buổi học ngày {day:%d/%m/%Y}. Học viên cần chú ý:",
    ]
    for number, student in enumerate(concerning, 1):
        level = insights_ai.LEVEL_TEXT[student.level]
        lines.append("")
        lines.append(f"{number}. {student.full_name} (rủi ro {level}): {'; '.join(f.text for f in student.factors)}")
        actions = insights_ai.advice_from_rules(student, advice_rules.matches_for(db, classroom.id, student))
        lines.extend("   " + line for line in actions.splitlines())
    lines += ["", "Gợi ý lấy từ bảng quy tắc nội bộ của trung tâm. Email tự động, thầy cô không cần trả lời."]
    return f"[EduCenter] Gợi ý hành động lớp {classroom.code}, buổi {day:%d/%m}", "\n".join(lines)


def send_email(to: str, subject: str, body: str) -> tuple[str, str | None]:
    if not settings.smtp_host:
        return "simulated", None
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = settings.smtp_from, to, subject
    message.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            if settings.smtp_starttls:
                smtp.starttls(context=ssl.create_default_context())
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password or "")
            smtp.send_message(message)
        return "sent", None
    except (OSError, smtplib.SMTPException) as exc:
        # Chỉ ghi loại lỗi, không ghi nội dung phản hồi có thể chứa thông tin đăng nhập
        logger.warning("Gửi email lỗi: %s", type(exc).__name__)
        return "failed", type(exc).__name__


def run_digest(db: Session, day: dt.date) -> dict:
    """Soạn (và gửi) email cho mọi lớp có lịch dạy ngày `day`. Chạy lại cùng ngày không gửi trùng."""
    counts = dict.fromkeys(("classes", "sent", "simulated", "no_email", "failed", "skipped", "no_concern"), 0)
    for classroom in crud.notifications.teaching_classes(db):
        if day.weekday() not in schedule_weekdays(classroom.schedule):
            continue
        counts["classes"] += 1
        if crud.notifications.digest_exists(db, classroom.id, day):
            counts["skipped"] += 1
            continue
        teacher = crud.users.get_by_id(db, classroom.teacher_id)
        composed = compose(db, classroom, teacher.full_name, day)
        if composed is None:
            counts["no_concern"] += 1
            continue
        subject, body = composed
        status, error = send_email(teacher.email, subject, body) if teacher.email else ("no_email", None)
        crud.notifications.add_email(
            db,
            class_id=classroom.id,
            teacher_id=teacher.id,
            to_email=teacher.email,
            session_date=day,
            subject=subject,
            body=body,
            status=status,
            error=error,
        )
        counts[status] += 1
    logger.info("Email nhắc việc cho buổi %s: %s", day, counts)
    return {"session_date": day, **counts}


def run_daily_digest(today: dt.date) -> dict:
    """07:00 hằng ngày: quét các buổi dạy của hôm qua (ngày dạy + 1)."""
    with SessionLocal() as db:
        return run_digest(db, today - dt.timedelta(days=1))
