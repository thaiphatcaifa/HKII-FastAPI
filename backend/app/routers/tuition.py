import datetime as dt
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, Response
from sqlalchemy.orm import Session

from app import crud
from app.db import get_db
from app.deps import current_user, require_roles, visible_student_ids
from app.errors import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.models import Role, TuitionStatus, User
from app.params import IdPath
from app.pagination import Page, page_params, set_total
from app.clock import today_vn
from app.schemas import (
    BankNoticeIn,
    BankNoticeOut,
    CoursePriceIn,
    CoursePriceOut,
    PromoActiveIn,
    PromoIn,
    PromoOut,
    QuoteOut,
    ReconcileOut,
    TuitionCreate,
    TuitionOut,
    TuitionSummary,
    TuitionUpdate,
)
from app.services import pricing
from app.services.tuition_jobs import reconcile, refresh_overdue

router = APIRouter(prefix="/tuition", tags=["tuition"])
admin_only = require_roles(Role.admin)
logger = logging.getLogger("hkii.tuition")


NO_MANUAL_AMOUNT = "Học phí do hệ thống tính theo bảng giá niêm yết, không nhập hay sửa số tiền được."


def _promo_or_error(db: Session, code: str | None):
    if not code or not code.strip():
        return None
    promo = crud.tuition.get_promo_by_code(db, code)
    if promo is None or not promo.is_active:
        raise BadRequestError("Mã khuyến mãi không tồn tại hoặc đã ngừng áp dụng.")
    return promo


def _quote(db: Session, class_id: int | None, promo_code: str | None) -> QuoteOut:
    """Tính học phí của một lớp: đơn giá x số buổi + học liệu, trừ phần trăm của mã khuyến mãi."""
    if class_id is None:
        raise BadRequestError("Chọn lớp để tính học phí theo bảng giá.")
    if crud.classes.get_class(db, class_id) is None:
        raise NotFoundError("Không tìm thấy lớp học.")
    price = crud.tuition.get_price(db, class_id)
    if price is None:
        raise BadRequestError("Lớp này chưa có giá niêm yết. Thêm giá trong mục Bảng giá trước.")
    promo = _promo_or_error(db, promo_code)
    base = pricing.base_amount(price.unit_price, price.sessions, price.materials_fee)
    discount, amount = pricing.apply_discount(base, promo.percent if promo else None)
    return QuoteOut(
        class_id=class_id,
        unit_price=price.unit_price,
        sessions=price.sessions,
        materials_fee=price.materials_fee,
        base_amount=base,
        promo_code=promo.code if promo else None,
        discount_percent=promo.percent if promo else 0,
        discount_amount=discount,
        amount=amount,
    )


def _price_row(classroom, price) -> CoursePriceOut:
    total = pricing.base_amount(price.unit_price, price.sessions, price.materials_fee) if price else None
    return CoursePriceOut(
        class_id=classroom.id,
        class_code=classroom.code,
        class_name=classroom.name,
        unit_price=price.unit_price if price else None,
        sessions=price.sessions if price else None,
        materials_fee=price.materials_fee if price else None,
        total=total,
    )


# ---------- Bảng giá niêm yết và mã khuyến mãi ----------
@router.get("/prices", response_model=list[CoursePriceOut])
def list_prices(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    return [_price_row(c, p) for c, p in crud.tuition.list_classes_with_price(db)]


@router.put("/prices/{class_id}", response_model=CoursePriceOut)
def set_price(class_id: IdPath, data: CoursePriceIn, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    classroom = crud.classes.get_class(db, class_id)
    if classroom is None:
        raise NotFoundError("Không tìm thấy lớp học.")
    price = crud.tuition.set_price(db, class_id, **data.model_dump())
    logger.info("Admin %s đặt giá niêm yết lớp %s", admin.username, classroom.code)
    return _price_row(classroom, price)


@router.get("/promos", response_model=list[PromoOut])
def list_promos(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    return crud.tuition.list_promos(db)


@router.post("/promos", response_model=PromoOut, status_code=201)
def create_promo(data: PromoIn, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    if crud.tuition.get_promo_by_code(db, data.code):
        raise ConflictError("Mã khuyến mãi đã tồn tại.")
    promo = crud.tuition.create_promo(db, **data.model_dump())
    logger.info("Admin %s tạo mã khuyến mãi %s (%d%%)", admin.username, promo.code, promo.percent)
    return promo


@router.patch("/promos/{promo_id}", response_model=PromoOut)
def update_promo(promo_id: IdPath, data: PromoActiveIn, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    promo = crud.tuition.get_promo(db, promo_id)
    if promo is None:
        raise NotFoundError("Không tìm thấy mã khuyến mãi.")
    return crud.tuition.set_promo_active(db, promo, data.is_active)


@router.get("/quote", response_model=QuoteOut)
def quote(class_id: int, promo_code: str | None = None, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    """Xem trước số tiền trước khi tạo khoản."""
    return _quote(db, class_id, promo_code)


# ---------- Đối soát chuyển khoản (mô phỏng dịch vụ trung gian) ----------
@router.post("/bank-notices", response_model=BankNoticeOut, status_code=201)
def add_bank_notice(data: BankNoticeIn, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    """Mô phỏng ngân hàng báo tiền về. Việc đối soát chạy lúc 08:30 hằng ngày hoặc khi bấm quét ngay."""
    notice = crud.tuition.add_notice(db, amount=data.amount, content=data.content)
    logger.info("Admin %s nhập thông báo tiền về id=%d", admin.username, notice.id)
    return notice


@router.get("/bank-notices", response_model=list[BankNoticeOut])
def list_bank_notices(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    return crud.tuition.recent_notices(db)


@router.post("/reconcile", response_model=ReconcileOut)
def reconcile_now(db: Session = Depends(get_db), _: User = Depends(admin_only)):
    """Quét ngay: đối soát thông báo tiền về rồi đánh dấu quá hạn (giống việc 08:30)."""
    return reconcile(db, today_vn())


@router.post("", response_model=TuitionOut, status_code=201)
def create_record(data: TuitionCreate, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    student = crud.users.get_by_id(db, data.student_id)
    if not student or student.role != Role.student:
        raise NotFoundError("Không tìm thấy học viên.")
    if data.amount is not None:
        raise BadRequestError(NO_MANUAL_AMOUNT)
    price = _quote(db, data.class_id, data.promo_code)
    record = crud.tuition.create_record(
        db,
        student_id=data.student_id,
        class_id=data.class_id,
        amount=price.amount,
        base_amount=price.base_amount,
        discount_percent=price.discount_percent,
        promo_code=price.promo_code,
        due_date=data.due_date,
        note=data.note,
    )
    logger.info("Admin %s tạo khoản học phí id=%d cho học viên id=%d", admin.username, record.id, data.student_id)
    return record


@router.get("", response_model=list[TuitionOut])
def list_records(
    response: Response,
    background_tasks: BackgroundTasks,
    student_id: int | None = None,
    status: TuitionStatus | None = None,
    page: Page = Depends(page_params),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    if user.role == Role.teacher:
        raise ForbiddenError("Giáo viên không xem học phí.")
    # Việc nền: sau khi trả kết quả, tự đánh dấu quá hạn để lần xem sau luôn mới
    background_tasks.add_task(refresh_overdue)
    items, total = crud.tuition.list_records(
        db,
        visible_ids=visible_student_ids(db, user),
        student_id=student_id,
        status=status,
        skip=page.skip,
        limit=page.limit,
    )
    set_total(response, total)
    return items


@router.post("/{record_id}/pay", response_model=TuitionOut)
def mark_paid(record_id: IdPath, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    record = crud.tuition.get_record(db, record_id)
    if record is None:
        raise NotFoundError("Không tìm thấy khoản học phí.")
    if record.status == TuitionStatus.paid:
        raise ConflictError("Khoản này đã được thanh toán.")
    paid = crud.tuition.mark_paid(db, record)
    logger.info("Admin %s ghi nhận thanh toán khoản học phí id=%d", admin.username, record_id)
    return paid


def _unpaid_record_or_error(db: Session, record_id: int):
    record = crud.tuition.get_record(db, record_id)
    if record is None:
        raise NotFoundError("Không tìm thấy khoản học phí.")
    if record.status == TuitionStatus.paid:
        raise ConflictError("Khoản này đã thanh toán nên không sửa hoặc xóa được.")
    return record


@router.patch("/{record_id}", response_model=TuitionOut)
def update_record(
    record_id: IdPath,
    data: TuitionUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(admin_only),
):
    """Sửa hạn đóng, ghi chú, mã khuyến mãi của khoản CHƯA đóng. Số tiền chỉ đổi khi đổi mã khuyến mãi."""
    record = _unpaid_record_or_error(db, record_id)
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise BadRequestError("Không có thông tin nào để sửa.")
    if "amount" in changes:
        raise BadRequestError(NO_MANUAL_AMOUNT)
    if "due_date" in changes and changes["due_date"] is None:
        raise BadRequestError("Hạn đóng không được để trống.")
    if "promo_code" in changes:
        if record.base_amount is None:
            raise BadRequestError("Khoản này tạo trước khi có bảng giá nên không áp mã khuyến mãi được.")
        promo = _promo_or_error(db, changes["promo_code"])
        percent = promo.percent if promo else 0
        changes["promo_code"] = promo.code if promo else None
        changes["discount_percent"] = percent
        changes["amount"] = pricing.apply_discount(record.base_amount, percent)[1]
    updated = crud.tuition.update_record(db, record, changes, dt.date.today())
    logger.info("Admin %s sửa khoản học phí id=%d (%s)", admin.username, record_id, ", ".join(sorted(changes)))
    return updated


@router.delete("/{record_id}", status_code=204)
def delete_record(record_id: IdPath, db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    """Xóa khoản học phí CHƯA đóng (tạo nhầm). Khoản đã đóng là chứng từ nên không xóa được (409)."""
    record = _unpaid_record_or_error(db, record_id)
    crud.tuition.delete_record(db, record)
    logger.info("Admin %s xóa khoản học phí id=%d", admin.username, record_id)


@router.post("/mark-overdue")
def mark_overdue(db: Session = Depends(get_db), admin: User = Depends(admin_only)):
    """Đánh dấu quá hạn các khoản chưa đóng có hạn trước hôm nay (tương đương tuitionAutoOverdue)."""
    updated = crud.tuition.mark_overdue(db, dt.date.today())
    logger.info("Admin %s đánh dấu quá hạn %d khoản học phí", admin.username, updated)
    return {"updated": updated}


@router.get("/summary", response_model=TuitionSummary)
def summary(background_tasks: BackgroundTasks, db: Session = Depends(get_db), _: User = Depends(admin_only)):
    background_tasks.add_task(refresh_overdue)
    totals, counts = crud.tuition.totals_by_status(db)
    return TuitionSummary(
        unpaid=totals["unpaid"], paid=totals["paid"], overdue=totals["overdue"], count_by_status=counts
    )
