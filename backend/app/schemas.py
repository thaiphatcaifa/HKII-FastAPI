import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import AiNoteStatus, AttendanceStatus, Role, TuitionStatus


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Auth / User ----------
class LoginIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"username": "admin", "password": "Hkii@12345"}]})

    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class UserOut(ORM):
    id: int
    username: str
    full_name: str
    email: str | None = None
    role: Role
    is_active: bool


class OAuth2Token(BaseModel):
    """Dạng trả về chuẩn của OAuth2 (dùng cho nút Authorize trên Swagger)."""

    access_token: str
    token_type: str = "bearer"


class TokenOut(OAuth2Token):
    user: UserOut


class ChangePasswordIn(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, max_length=128)


class UserCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"username": "hv09", "full_name": "Nguyễn Văn An", "password": "MatKhau@123", "role": "student"}]
        }
    )

    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    full_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=128)
    role: Role
    email: str | None = Field(default=None, max_length=254, pattern=EMAIL_PATTERN)


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    role: Role | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
    email: str | None = Field(default=None, max_length=254, pattern=EMAIL_PATTERN)


class ChildLinkIn(BaseModel):
    student_id: int


# ---------- Class ----------
class ClassCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"code": "IELTS-C1", "name": "IELTS Advanced C1", "schedule": "T2-T4 18:00", "teacher_id": 2}]}
    )

    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=120)
    schedule: str | None = Field(default=None, max_length=200)
    teacher_id: int | None = None


class ClassReplace(BaseModel):
    """Dùng cho PUT: thay thế toàn bộ thông tin lớp."""

    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=120)
    schedule: str | None = Field(default=None, max_length=200)
    teacher_id: int | None = None


class ClassUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    schedule: str | None = Field(default=None, max_length=200)
    teacher_id: int | None = None


class ClassOut(ORM):
    id: int
    code: str
    name: str
    schedule: str | None
    teacher_id: int | None


class EnrollIn(BaseModel):
    student_id: int


# ---------- Attendance ----------
class AttendanceRecordIn(BaseModel):
    student_id: int
    status: AttendanceStatus
    note: str | None = Field(default=None, max_length=300)


class AttendanceBatchIn(BaseModel):
    class_id: int
    date: dt.date
    records: list[AttendanceRecordIn] = Field(min_length=1)


class AttendanceOut(ORM):
    id: int
    class_id: int
    student_id: int
    date: dt.date
    status: AttendanceStatus
    note: str | None


class AttendanceSummary(BaseModel):
    student_id: int
    total: int
    present: int
    late: int
    absent: int
    excused: int
    attendance_rate: float | None  # (present+late)/(total-excused), None nếu chưa có buổi nào


# ---------- Score ----------
class ScoreCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"class_id": 1, "student_id": 4, "kind": "midterm", "value": 8.5, "max_value": 10}]}
    )

    class_id: int
    student_id: int
    kind: str = Field(min_length=1, max_length=40)
    value: float = Field(ge=0)
    max_value: float = Field(default=10, gt=0)
    note: str | None = Field(default=None, max_length=300)


class ScoreUpdate(BaseModel):
    value: float | None = Field(default=None, ge=0)
    note: str | None = Field(default=None, max_length=300)


class ScoreOut(ORM):
    id: int
    class_id: int
    student_id: int
    kind: str
    value: float
    max_value: float
    note: str | None


class ScoreClassSummary(BaseModel):
    class_id: int
    count: int
    average_10: float  # quy về thang 10


# ---------- Tuition ----------
class TuitionCreate(BaseModel):
    """Học phí do hệ thống tính theo bảng giá của lớp, trừ mã khuyến mãi nếu có."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"student_id": 4, "class_id": 1, "due_date": "2026-12-31", "promo_code": "KHAIGIANG10"}]
        }
    )

    student_id: int
    class_id: int | None = None
    due_date: dt.date
    note: str | None = Field(default=None, max_length=300)
    promo_code: str | None = Field(default=None, max_length=32)
    amount: float | None = Field(default=None, gt=0, description="Không dùng: gửi lên sẽ bị từ chối.")


class TuitionUpdate(BaseModel):
    """Sửa khoản học phí CHƯA đóng: hạn đóng, ghi chú, mã khuyến mãi (gửi trường nào sửa trường đó)."""

    model_config = ConfigDict(json_schema_extra={"examples": [{"due_date": "2026-12-15", "promo_code": "SUKIEN20"}]})

    due_date: dt.date | None = None
    note: str | None = Field(default=None, max_length=300)
    promo_code: str | None = Field(default=None, max_length=32)
    amount: float | None = Field(default=None, gt=0, description="Không dùng: số tiền không sửa tay được.")


class TuitionOut(ORM):
    id: int
    student_id: int
    class_id: int | None
    amount: float
    base_amount: float | None
    discount_percent: int | None
    promo_code: str | None
    due_date: dt.date
    status: TuitionStatus
    paid_at: dt.datetime | None
    note: str | None
    transfer_code: str


class BankNoticeIn(BaseModel):
    """Mô phỏng thông báo "tiền về" mà dịch vụ trung gian đẩy sang."""

    model_config = ConfigDict(
        str_strip_whitespace=True, json_schema_extra={"examples": [{"amount": 3800000, "content": "HP1 hoc phi"}]}
    )

    amount: float = Field(gt=0)
    content: str = Field(min_length=1, max_length=200)


class BankNoticeOut(ORM):
    id: int
    amount: float
    content: str
    received_at: dt.datetime
    processed_at: dt.datetime | None
    result: str | None
    tuition_id: int | None


class ReconcileOut(BaseModel):
    processed: int
    paid: int
    overdue: int


class CoursePriceIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"unit_price": 150000, "sessions": 24, "materials_fee": 200000}]})

    unit_price: float = Field(gt=0)
    sessions: int = Field(ge=1, le=300)
    materials_fee: float = Field(default=0, ge=0)


class CoursePriceOut(BaseModel):
    class_id: int
    class_code: str
    class_name: str
    unit_price: float | None
    sessions: int | None
    materials_fee: float | None
    total: float | None  # None: lớp chưa có giá niêm yết


class PromoIn(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={"examples": [{"code": "KHAIGIANG10", "percent": 10, "description": "Ưu đãi khai giảng"}]},
    )

    code: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    percent: int = Field(ge=1, le=90)
    description: str | None = Field(default=None, max_length=200)


class PromoActiveIn(BaseModel):
    is_active: bool


class PromoOut(ORM):
    id: int
    code: str
    percent: int
    description: str | None
    is_active: bool


class QuoteOut(BaseModel):
    class_id: int
    unit_price: float
    sessions: int
    materials_fee: float
    base_amount: float
    promo_code: str | None
    discount_percent: int
    discount_amount: float
    amount: float


class TuitionSummary(BaseModel):
    unpaid: float
    paid: float
    overdue: float
    count_by_status: dict[str, int]


# ---------- Coach ----------
class CoachIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"prompt_id": "t2-1", "text": "Some people think that sharing knowledge helps the economy."}]
        }
    )

    kind: Literal["writing"] = "writing"  # chỉ còn chấm bài viết (IELTS Writing Task 2)
    prompt_id: str = Field(min_length=1, max_length=40)
    text: str = Field(min_length=20, max_length=4000)


class WritingPromptOut(BaseModel):
    id: str
    title: str
    question: str
    sample: str | None = None  # bài mẫu để thử nhanh


class WritingPromptsOut(BaseModel):
    min_words: int
    prompts: list[WritingPromptOut]


# Khóa lưu trong CSDL. Với bài Task 2: development = TR, coherence = CC, vocabulary = LR, grammar = GRA.
COACH_CRITERIA = ("grammar", "vocabulary", "coherence", "development")


class CoachErrorItem(BaseModel):
    original: str  # đoạn trích nguyên văn trong bài
    corrected: str
    explanation: str = ""


class CoachAnalysis(BaseModel):
    """Kết quả chấm có cấu trúc. Dùng chung để kiểm tra dữ liệu Gemini trả về và để trả ra API."""

    scores: dict[str, float]  # band 4-9 (lượt Task 2) hoặc thang 10 (lượt cũ)
    errors: list[CoachErrorItem] = Field(default_factory=list)
    strengths: str = ""
    tips: list[str] = Field(default_factory=list)
    # Chỉ có ở lượt chấm Task 2; lượt cũ để trống
    framework: str | None = None  # "ielts_task2"
    prompt_id: str | None = None
    prompt_title: str | None = None
    word_count: int | None = None
    off_topic: bool = False
    overview: str = ""
    comments: dict[str, str] = Field(default_factory=dict)  # nhận xét theo tiêu chí
    next_steps: dict[str, str] = Field(default_factory=dict)  # việc cần làm để lên band
    evidence: dict[str, list[str]] = Field(default_factory=dict)  # trích dẫn làm căn cứ chấm

    @field_validator("scores")
    @classmethod
    def _clean_scores(cls, value: dict[str, float]) -> dict[str, float]:
        cleaned = {k: round(min(max(v, 0.0), 10.0), 1) for k, v in value.items() if k in COACH_CRITERIA}
        if not cleaned:
            raise ValueError("Không có điểm tiêu chí hợp lệ.")
        return cleaned

    @field_validator("errors")
    @classmethod
    def _cap_errors(cls, value: list[CoachErrorItem]) -> list[CoachErrorItem]:
        return value[:8]

    @field_validator("tips")
    @classmethod
    def _clean_tips(cls, value: list[str]) -> list[str]:
        return [t.strip() for t in value if t and t.strip()][:4]


class CoachOut(ORM):
    id: int
    kind: str
    feedback: str  # bản chữ của nhận xét (giữ cho các lượt cũ chưa có analysis)
    provider: str
    overall: float | None = None
    analysis: CoachAnalysis | None = None
    created_at: dt.datetime


class CoachPoint(BaseModel):
    id: int
    kind: str
    provider: str
    overall: float
    scores: dict[str, float]
    created_at: dt.datetime


class CoachProgressOut(BaseModel):
    points: list[CoachPoint]  # cũ -> mới, chỉ gồm các lượt có điểm
    average: float | None
    best: float | None


# ---------- AI: cảnh báo rủi ro + nhận xét học viên ----------
class RiskOut(BaseModel):
    student_id: int
    full_name: str
    level: Literal["high", "medium", "low"]
    points: int  # tổng điểm rủi ro (0-100), càng cao càng đáng lo
    enough_data: bool  # False: chưa đủ buổi/điểm để kết luận
    reasons: list[str]
    sessions: int
    attendance_rate: float | None
    absent_streak: int
    score_count: int
    average_10: float | None


class AdviceIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"class_id": 1, "student_id": 4}]})

    class_id: int = Field(ge=1)
    student_id: int = Field(ge=1)


class AdviceOut(ORM):
    id: int
    class_id: int
    student_id: int
    content: str
    provider: str
    created_at: dt.datetime
    sources: list[str] = Field(default_factory=list)  # căn cứ theo bảng quy tắc nội bộ


class ReviewCreateIn(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"class_id": 1, "student_id": 4}]})

    class_id: int = Field(ge=1)
    student_id: int = Field(ge=1)


class ReviewUpdateIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    content: str = Field(min_length=10, max_length=3000)


class ReviewManualIn(BaseModel):
    """Nhận xét do giáo viên tự viết (không qua AI)."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={"examples": [{"class_id": 1, "student_id": 4, "content": "Em đã tiến bộ ở phần viết đoạn."}]},
    )

    class_id: int = Field(ge=1)
    student_id: int = Field(ge=1)
    content: str = Field(min_length=10, max_length=3000)


class ReviewOut(ORM):
    id: int
    class_id: int
    student_id: int
    content: str
    provider: str
    status: AiNoteStatus
    created_at: dt.datetime
    updated_at: dt.datetime
    published_at: dt.datetime | None


class AiStatusOut(BaseModel):
    state: Literal["ok", "overloaded", "down", "cost", "unknown"]
    label: str
    checked_at: dt.datetime | None


# ---------- Email nhắc việc cho giáo viên ----------
class DigestRunOut(BaseModel):
    session_date: dt.date
    classes: int  # số lớp có lịch ngày đó
    sent: int
    simulated: int
    no_email: int
    failed: int
    skipped: int  # đã có email cho ngày này rồi
    no_concern: int  # không có học viên cần chú ý nên không gửi


class EmailOut(BaseModel):
    id: int
    class_id: int
    class_code: str
    teacher_name: str | None
    to_email: str | None
    session_date: dt.date
    subject: str
    body: str
    status: str
    error: str | None
    created_at: dt.datetime


# ---------- Nhập người dùng từ CSV ----------
class ImportRowError(BaseModel):
    line: int
    username: str | None = None
    reason: str


class ImportResult(BaseModel):
    created: int
    skipped: int
    errors: list[ImportRowError]
