"""Giờ Việt Nam. Máy chủ và CSDL lưu UTC; lịch dạy, việc chạy theo giờ tính theo Asia/Ho_Chi_Minh."""
import datetime as dt
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    VIETNAM = ZoneInfo("Asia/Ho_Chi_Minh")
except ZoneInfoNotFoundError:  # máy không có bảng múi giờ: Việt Nam luôn UTC+7, không đổi giờ mùa
    VIETNAM = dt.timezone(dt.timedelta(hours=7))


def now_vn() -> dt.datetime:
    return dt.datetime.now(VIETNAM)


def today_vn() -> dt.date:
    return now_vn().date()
