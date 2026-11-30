"""Email gợi ý hành động cho giáo viên: quét theo lịch dạy, không gửi trùng, quyền xem."""
import datetime as dt
import smtplib

from app.config import settings
from app.services import teacher_digest
from tests.conftest import login, user_id

# 2026-11-30 là Thứ Hai: lớp IELTS-A1 (T2-T4) có lịch; 2026-12-01 là Thứ Ba: IELTS-B2 (T3-T5)
MONDAY, TUESDAY = "2026-11-30", "2026-12-01"


def run(client, admin, day):
    r = client.post(f"/notifications/teacher-digest?session_date={day}", headers=admin)
    assert r.status_code == 200, r.text
    return r.json()


def test_weekdays_from_schedule_text():
    assert teacher_digest.schedule_weekdays("T2-T4 18:00") == {0, 2}
    assert teacher_digest.schedule_weekdays("T7 09:00") == {5}
    assert teacher_digest.schedule_weekdays("CN") == {6}
    assert teacher_digest.schedule_weekdays("Tối thứ ba") == set()


def test_digest_runs_once_per_class_and_day(client, admin, teacher):
    first = run(client, admin, MONDAY)
    assert first["classes"] == 1 and first["simulated"] == 1
    emails = client.get("/notifications/emails", headers=teacher).json()
    assert emails[0]["class_code"] == "IELTS-A1" and emails[0]["to_email"] == "gv.lan@educenter.example"
    assert "Học viên cần chú ý" in emails[0]["body"] and "   - " in emails[0]["body"]
    again = run(client, admin, MONDAY)
    assert again["skipped"] == 1 and again["simulated"] == 0
    # Giáo viên khác không thấy email của gv.lan
    assert client.get("/notifications/emails", headers=login(client, "gv.minh")).json() == []


def test_digest_uses_smtp_when_configured(client, admin, monkeypatch):
    sent = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            assert host == "smtp.example"

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self, context=None):
            pass

        def send_message(self, message):
            sent.append(message)

    monkeypatch.setattr(settings, "smtp_host", "smtp.example")
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    result = run(client, admin, TUESDAY)
    assert result["sent"] == len(sent) == 1 and sent[0]["To"] == "gv.lan@educenter.example"


def test_digest_failure_and_missing_email(client, admin, monkeypatch):
    def refuse(*args, **kwargs):
        raise ConnectionRefusedError()

    monkeypatch.setattr(settings, "smtp_host", "smtp.example")
    monkeypatch.setattr(smtplib, "SMTP", refuse)
    assert run(client, admin, MONDAY)["failed"] == 1
    lan = user_id(client, admin, "gv.lan")
    # Giáo viên chưa có email thì ghi nhận, không gửi
    from app.db import SessionLocal
    from app.models import User

    with SessionLocal() as db:
        db.get(User, lan).email = None
        db.commit()
    assert run(client, admin, TUESDAY)["no_email"] == 1


def test_daily_job_looks_at_yesterday(client):
    assert teacher_digest.run_daily_digest(dt.date(2026, 12, 1))["session_date"] == dt.date(2026, 11, 30)


def test_notification_permissions(client, teacher, student, parent):
    for headers in (teacher, student, parent):
        assert client.post("/notifications/teacher-digest", headers=headers).status_code == 403
    for headers in (student, parent):
        assert client.get("/notifications/emails", headers=headers).status_code == 403


def test_admin_can_set_user_email(client, admin):
    lan = user_id(client, admin, "gv.lan")
    r = client.patch(f"/users/{lan}", json={"email": "lan.moi@educenter.example"}, headers=admin)
    assert r.status_code == 200 and r.json()["email"] == "lan.moi@educenter.example"
    assert client.patch(f"/users/{lan}", json={"email": "khong-phai-email"}, headers=admin).status_code == 422
