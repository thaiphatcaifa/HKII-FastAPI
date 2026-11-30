"""Tính học phí theo giá niêm yết và mã khuyến mãi: giá gốc = đơn giá x số buổi + học liệu."""
from decimal import ROUND_HALF_UP, Decimal


def base_amount(unit_price, sessions: int, materials_fee) -> Decimal:
    return Decimal(str(unit_price)) * sessions + Decimal(str(materials_fee))


def apply_discount(base, percent: int | None) -> tuple[Decimal, Decimal]:
    """Trả về (số tiền được giảm, số phải đóng), làm tròn tới đồng."""
    base = Decimal(str(base))
    discount = (base * Decimal(percent or 0) / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return discount, base - discount
