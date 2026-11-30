import datetime as dt
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.crud.common import paginate
from app.models import Classroom, CoursePrice, PaymentNotice, PromoCode, TuitionRecord, TuitionStatus, utcnow


def create_record(
    db: Session,
    *,
    student_id: int,
    class_id: int,
    amount,
    base_amount,
    discount_percent: int,
    promo_code: str | None,
    due_date: dt.date,
    note,
) -> TuitionRecord:
    record = TuitionRecord(
        student_id=student_id,
        class_id=class_id,
        amount=Decimal(str(amount)),
        base_amount=Decimal(str(base_amount)),
        discount_percent=discount_percent,
        promo_code=promo_code,
        due_date=due_date,
        note=note,
        status=TuitionStatus.unpaid,
    )
    db.add(record)
    db.commit()
    return record


def get_record(db: Session, record_id: int) -> TuitionRecord | None:
    return db.get(TuitionRecord, record_id)


def list_records(
    db: Session,
    *,
    visible_ids: set[int] | None,
    student_id: int | None,
    status: TuitionStatus | None,
    skip: int,
    limit: int,
):
    query = select(TuitionRecord).order_by(TuitionRecord.due_date.desc(), TuitionRecord.id.desc())
    if visible_ids is not None:
        query = query.where(TuitionRecord.student_id.in_(list(visible_ids)))
    if student_id is not None:
        query = query.where(TuitionRecord.student_id == student_id)
    if status is not None:
        query = query.where(TuitionRecord.status == status)
    return paginate(db, query, skip, limit)


def mark_paid(db: Session, record: TuitionRecord) -> TuitionRecord:
    record.status = TuitionStatus.paid
    record.paid_at = utcnow()
    db.commit()
    return record


def update_record(db: Session, record: TuitionRecord, changes: dict, today: dt.date) -> TuitionRecord:
    """Sửa khoản chưa đóng rồi tính lại trạng thái theo hạn đóng mới (quá hạn hay chưa đóng).

    `changes` chỉ chứa số tiền khi router tính lại từ mã khuyến mãi, không bao giờ do người dùng nhập.
    """
    for key in ("amount", "discount_percent", "promo_code"):
        if key in changes:
            setattr(record, key, changes[key])
    if "due_date" in changes:
        record.due_date = changes["due_date"]
    if "note" in changes:
        record.note = changes["note"]
    record.status = TuitionStatus.overdue if record.due_date < today else TuitionStatus.unpaid
    db.commit()
    return record


def delete_record(db: Session, record: TuitionRecord) -> None:
    db.delete(record)
    db.commit()


def mark_overdue(db: Session, today: dt.date) -> int:
    result = db.execute(
        update(TuitionRecord)
        .where(TuitionRecord.status == TuitionStatus.unpaid, TuitionRecord.due_date < today)
        .values(status=TuitionStatus.overdue)
    )
    db.commit()
    return result.rowcount


# ---------- Thông báo tiền về ----------
def add_notice(db: Session, *, amount, content: str) -> PaymentNotice:
    notice = PaymentNotice(amount=Decimal(str(amount)), content=content)
    db.add(notice)
    db.commit()
    return notice


def pending_notices(db: Session) -> list[PaymentNotice]:
    query = select(PaymentNotice).where(PaymentNotice.processed_at.is_(None))
    return list(db.scalars(query.order_by(PaymentNotice.received_at, PaymentNotice.id)).all())


def recent_notices(db: Session, limit: int = 50) -> list[PaymentNotice]:
    query = select(PaymentNotice).order_by(PaymentNotice.received_at.desc(), PaymentNotice.id.desc())
    return list(db.scalars(query.limit(limit)).all())


def close_notice(db: Session, notice: PaymentNotice, result: str, tuition_id: int | None) -> None:
    notice.processed_at = utcnow()
    notice.result = result
    notice.tuition_id = tuition_id
    db.commit()


# ---------- Bảng giá và mã khuyến mãi ----------
def get_price(db: Session, class_id: int) -> CoursePrice | None:
    return db.get(CoursePrice, class_id)


def list_classes_with_price(db: Session) -> list[tuple[Classroom, CoursePrice | None]]:
    query = select(Classroom, CoursePrice).outerjoin(CoursePrice, CoursePrice.class_id == Classroom.id)
    return [(row[0], row[1]) for row in db.execute(query.order_by(Classroom.code))]


def set_price(db: Session, class_id: int, *, unit_price, sessions: int, materials_fee) -> CoursePrice:
    price = db.get(CoursePrice, class_id)
    if price is None:
        price = CoursePrice(class_id=class_id)
        db.add(price)
    price.unit_price = Decimal(str(unit_price))
    price.sessions = sessions
    price.materials_fee = Decimal(str(materials_fee))
    price.updated_at = utcnow()
    db.commit()
    return price


def get_promo_by_code(db: Session, code: str) -> PromoCode | None:
    return db.scalar(select(PromoCode).where(PromoCode.code == code.strip().upper()))


def get_promo(db: Session, promo_id: int) -> PromoCode | None:
    return db.get(PromoCode, promo_id)


def list_promos(db: Session) -> list[PromoCode]:
    return list(db.scalars(select(PromoCode).order_by(PromoCode.code)).all())


def create_promo(db: Session, *, code: str, percent: int, description: str | None) -> PromoCode:
    promo = PromoCode(code=code.upper(), percent=percent, description=description, is_active=True)
    db.add(promo)
    db.commit()
    return promo


def set_promo_active(db: Session, promo: PromoCode, is_active: bool) -> PromoCode:
    promo.is_active = is_active
    db.commit()
    return promo


def totals_by_status(db: Session) -> tuple[dict[str, float], dict[str, int]]:
    rows = db.execute(
        select(TuitionRecord.status, func.count(), func.coalesce(func.sum(TuitionRecord.amount), 0)).group_by(
            TuitionRecord.status
        )
    ).all()
    totals = {s.value: 0.0 for s in TuitionStatus}
    counts = {s.value: 0 for s in TuitionStatus}
    for status, count, total in rows:
        totals[status.value] = float(total)
        counts[status.value] = int(count)
    return totals, counts
