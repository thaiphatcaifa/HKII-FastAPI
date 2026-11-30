"""Việc chạy theo giờ Việt Nam, chạy trong tiến trình API (không cần cron hay thư viện ngoài).

Mỗi việc chạy nhiều nhất một lần mỗi ngày, trong khoảng một giờ kể từ giờ đã đặt. Khởi động máy chủ
sau khoảng đó thì chờ ngày kế tiếp (admin vẫn bấm chạy tay được trên giao diện).
"""
import asyncio
import datetime as dt
import logging
from dataclasses import dataclass
from typing import Callable

from starlette.concurrency import run_in_threadpool

from app.clock import now_vn

logger = logging.getLogger("hkii.jobs")

WINDOW = dt.timedelta(hours=1)


@dataclass
class Job:
    name: str
    at: dt.time  # giờ Việt Nam
    run: Callable[[dt.date], object]
    last_run: dt.date | None = None

    def due(self, now: dt.datetime) -> bool:
        start = dt.datetime.combine(now.date(), self.at, tzinfo=now.tzinfo)
        return self.last_run != now.date() and start <= now < start + WINDOW


def parse_time(value: str) -> dt.time:
    hour, minute = value.split(":")
    return dt.time(int(hour), int(minute))


async def run_due(jobs: list[Job], now: dt.datetime) -> list[str]:
    ran = []
    for job in jobs:
        if job.due(now):
            job.last_run = now.date()
            try:
                await run_in_threadpool(job.run, now.date())
                ran.append(job.name)
            except Exception:  # lỗi một việc không được làm dừng bộ hẹn giờ
                logger.exception("Việc %s lỗi", job.name)
    return ran


async def run_forever(jobs: list[Job], interval: float = 30) -> None:
    logger.info("Bộ hẹn giờ: %s", ", ".join(f"{j.name} lúc {j.at:%H:%M}" for j in jobs))
    while True:
        await run_due(jobs, now_vn())
        await asyncio.sleep(interval)
