"""Mô hình dữ liệu PostgreSQL, thay cho các node RTDB:
users/userAuth/loginAttempts, classes, attendance, scores, tuitionRecords, coachHistory.
"""
import datetime as dt
import enum
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    JSON,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def as_utc(value: dt.datetime) -> dt.datetime:
    """SQLite trả về datetime không múi giờ; coi như UTC."""
    return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)


class Role(str, enum.Enum):
    admin = "admin"
    teacher = "teacher"
    student = "student"
    parent = "parent"


class AttendanceStatus(str, enum.Enum):
    present = "present"
    absent = "absent"
    excused = "excused"  # vắng có phép
    late = "late"


class TuitionStatus(str, enum.Enum):
    unpaid = "unpaid"
    paid = "paid"
    overdue = "overdue"


class AiNoteKind(str, enum.Enum):
    review = "review"  # nhận xét học viên (nháp -> giáo viên duyệt -> công bố cho học viên/phụ huynh)
    advice = "advice"  # gợi ý hành động cho giáo viên về học viên có rủi ro (không bao giờ công bố)


class AiNoteStatus(str, enum.Enum):
    draft = "draft"
    published = "published"


def _enum(enum_cls, length: int = 16):
    # Lưu giá trị chữ thường dạng VARCHAR, không dùng ENUM gốc của PostgreSQL
    return Enum(
        enum_cls,
        native_enum=False,
        length=length,
        values_callable=lambda e: [m.value for m in e],
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(254))  # để gửi email nhắc việc cho giáo viên
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(_enum(Role))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ParentStudent(Base):
    """Liên kết phụ huynh - học viên (node parentLinks)."""

    __tablename__ = "parent_students"

    parent_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)


class Classroom(Base):
    __tablename__ = "classes"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    schedule: Mapped[str | None] = mapped_column(String(200))
    teacher_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("class_id", "student_id", name="uq_enrollment"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    enrolled_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (UniqueConstraint("class_id", "student_id", "date", name="uq_attendance_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    date: Mapped[dt.date] = mapped_column(Date, index=True)
    status: Mapped[AttendanceStatus] = mapped_column(_enum(AttendanceStatus))
    note: Mapped[str | None] = mapped_column(String(300))
    recorded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    recorded_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Score(Base):
    __tablename__ = "scores"

    id: Mapped[int] = mapped_column(primary_key=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(40))  # quiz, midterm, final, ...
    value: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    max_value: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("10"))
    note: Mapped[str | None] = mapped_column(String(300))
    recorded_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    recorded_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TuitionRecord(Base):
    __tablename__ = "tuition_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    class_id: Mapped[int | None] = mapped_column(ForeignKey("classes.id", ondelete="SET NULL"))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))  # số phải đóng, đã trừ khuyến mãi
    # Giá gốc theo bảng giá lúc tạo, phần trăm và mã đã áp (NULL ở các khoản tạo trước khi có bảng giá)
    base_amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    discount_percent: Mapped[int | None] = mapped_column(Integer)
    promo_code: Mapped[str | None] = mapped_column(String(32))
    due_date: Mapped[dt.date] = mapped_column(Date, index=True)
    status: Mapped[TuitionStatus] = mapped_column(_enum(TuitionStatus), default=TuitionStatus.unpaid)
    paid_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    @property
    def transfer_code(self) -> str:
        """Nội dung chuyển khoản để đối soát tự động."""
        return f"HP{self.id}"


class PaymentNotice(Base):
    """Thông báo tiền về từ ngân hàng. Bản demo do admin nhập để mô phỏng dịch vụ trung gian."""

    __tablename__ = "payment_notices"

    id: Mapped[int] = mapped_column(primary_key=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    content: Mapped[str] = mapped_column(String(200))  # nội dung chuyển khoản
    received_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    processed_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    result: Mapped[str | None] = mapped_column(String(32))  # matched | wrong_amount | not_found | already_paid
    tuition_id: Mapped[int | None] = mapped_column(ForeignKey("tuition_records.id", ondelete="SET NULL"))


class EmailOutbox(Base):
    """Email gợi ý hành động đã soạn cho giáo viên (mỗi lớp mỗi ngày dạy nhiều nhất một email)."""

    __tablename__ = "email_outbox"
    __table_args__ = (UniqueConstraint("class_id", "session_date", name="uq_digest_class_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"), index=True)
    teacher_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    to_email: Mapped[str | None] = mapped_column(String(254))
    session_date: Mapped[dt.date] = mapped_column(Date)
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16))  # sent | simulated | no_email | failed
    error: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class CoursePrice(Base):
    """Giá niêm yết của một lớp: học phí = đơn giá mỗi buổi x số buổi + học liệu."""

    __tablename__ = "course_prices"

    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"), primary_key=True)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    sessions: Mapped[int] = mapped_column(Integer)
    materials_fee: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"))
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PromoCode(Base):
    __tablename__ = "promo_codes"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)  # lưu chữ hoa
    percent: Mapped[int] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(String(200))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CoachSession(Base):
    """Lịch sử AI Coach (node coachHistory/coachUsage)."""

    __tablename__ = "coach_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(16))  # writing (lượt cũ có thể là speaking)
    input_text: Mapped[str] = mapped_column(Text)
    feedback: Mapped[str] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String(32))  # gemini | rules
    # Kết quả có cấu trúc: điểm từng tiêu chí, lỗi kèm câu sửa, gợi ý. NULL ở các lượt cũ.
    analysis: Mapped[dict | None] = mapped_column(JSON)
    overall: Mapped[float | None] = mapped_column(Float)  # band 4-9 (lượt Task 2) hoặc điểm thang 10 (lượt cũ)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class AiNote(Base):
    """Nội dung do AI soạn cho giáo viên: nhận xét học viên và gợi ý hành động.

    Nhận xét (review) đi qua quy trình nháp -> giáo viên sửa/duyệt -> công bố; chỉ bản đã công bố
    mới hiện với học viên/phụ huynh. Gợi ý (advice) chỉ dành cho giáo viên.
    """

    __tablename__ = "ai_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[AiNoteKind] = mapped_column(_enum(AiNoteKind), index=True)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    author_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    content: Mapped[str] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String(32))  # gemini | rules | teacher (giáo viên tự viết)
    status: Mapped[AiNoteStatus] = mapped_column(_enum(AiNoteStatus), default=AiNoteStatus.draft)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    published_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
