"""Sửa, xóa khoản học phí (PATCH, DELETE /tuition/{id}): chỉ admin, chỉ khoản chưa đóng."""
import asyncio
import datetime as dt

from app.clock import VIETNAM
from app.services import scheduler
from tests.conftest import user_id

A1_PRICE = 150_000 * 24 + 200_000  # giá niêm yết mẫu của IELTS-A1


def class_id(client, admin, code="IELTS-A1"):
    return next(c["id"] for c in client.get("/classes", headers=admin).json() if c["code"] == code)


def _new_record(client, admin, due="2030-01-31", **extra):
    sid = user_id(client, admin, "hv02")
    body = {"student_id": sid, "class_id": class_id(client, admin), "due_date": due, "note": "Tháng 1", **extra}
    r = client.post("/tuition", json=body, headers=admin)
    assert r.status_code == 201, r.text
    return r.json()


def test_patch_unpaid_record(client, admin):
    rec = _new_record(client, admin)
    assert rec["amount"] == A1_PRICE and rec["base_amount"] == A1_PRICE and rec["discount_percent"] == 0
    assert client.patch(f"/tuition/{rec['id']}", json={"amount": 1_800_000}, headers=admin).status_code == 400
    r = client.patch(f"/tuition/{rec['id']}", json={"promo_code": "khaigiang10", "note": "Điều chỉnh"}, headers=admin)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["amount"] == A1_PRICE * 0.9 and body["promo_code"] == "KHAIGIANG10"
    assert body["note"] == "Điều chỉnh"
    assert body["due_date"] == "2030-01-31"  # trường không gửi thì giữ nguyên
    assert body["status"] == "unpaid"


def test_patch_due_date_recomputes_status(client, admin):
    rec = _new_record(client, admin)
    past = (dt.date.today() - dt.timedelta(days=3)).isoformat()
    r = client.patch(f"/tuition/{rec['id']}", json={"due_date": past}, headers=admin)
    assert r.json()["status"] == "overdue"
    future = (dt.date.today() + dt.timedelta(days=10)).isoformat()
    r = client.patch(f"/tuition/{rec['id']}", json={"due_date": future}, headers=admin)
    assert r.json()["status"] == "unpaid"  # gia hạn thì khoản quá hạn trở lại chưa đóng


def test_patch_rejects_bad_input(client, admin):
    rec = _new_record(client, admin)
    assert client.patch(f"/tuition/{rec['id']}", json={}, headers=admin).status_code == 400
    assert client.patch(f"/tuition/{rec['id']}", json={"amount": None}, headers=admin).status_code == 400
    assert client.patch(f"/tuition/{rec['id']}", json={"due_date": None}, headers=admin).status_code == 400
    assert client.patch(f"/tuition/{rec['id']}", json={"amount": 0}, headers=admin).status_code == 422
    assert client.patch(f"/tuition/{rec['id']}", json={"note": "x" * 301}, headers=admin).status_code == 422
    # Ghi chú được phép xóa trắng
    r = client.patch(f"/tuition/{rec['id']}", json={"note": None}, headers=admin)
    assert r.status_code == 200 and r.json()["note"] is None


def test_paid_record_cannot_be_edited_or_deleted(client, admin):
    rec = _new_record(client, admin)
    assert client.post(f"/tuition/{rec['id']}/pay", headers=admin).status_code == 200
    assert client.patch(f"/tuition/{rec['id']}", json={"amount": 1}, headers=admin).status_code == 409
    assert client.delete(f"/tuition/{rec['id']}", headers=admin).status_code == 409


def test_delete_unpaid_record(client, admin):
    rec = _new_record(client, admin)
    assert client.delete(f"/tuition/{rec['id']}", headers=admin).status_code == 204
    ids = [t["id"] for t in client.get("/tuition", headers=admin).json()]
    assert rec["id"] not in ids
    assert client.delete(f"/tuition/{rec['id']}", headers=admin).status_code == 404
    assert client.patch(f"/tuition/{rec['id']}", json={"amount": 5}, headers=admin).status_code == 404


def test_amount_comes_from_price_list_and_promo(client, admin):
    cid = class_id(client, admin)
    sid = user_id(client, admin, "hv03")
    body = {"student_id": sid, "class_id": cid, "due_date": "2030-01-31"}
    manual = client.post("/tuition", json={**body, "amount": 1000}, headers=admin)
    assert manual.status_code == 400 and "bảng giá" in manual.json()["detail"]

    discounted = client.post("/tuition", json={**body, "promo_code": "SUKIEN20"}, headers=admin).json()
    assert discounted["amount"] == A1_PRICE * 0.8 and discounted["discount_percent"] == 20
    quote = client.get(f"/tuition/quote?class_id={cid}&promo_code=SUKIEN20", headers=admin).json()
    assert quote["amount"] == discounted["amount"] and quote["discount_amount"] == A1_PRICE * 0.2

    assert client.post("/tuition", json={**body, "promo_code": "KHONGCO"}, headers=admin).status_code == 400
    assert client.post("/tuition", json={"student_id": sid, "due_date": "2030-01-31"}, headers=admin).status_code == 400

    # Đổi giá niêm yết: khoản mới theo giá mới, khoản cũ giữ nguyên
    new_price = {"unit_price": 200_000, "sessions": 10, "materials_fee": 0}
    assert client.put(f"/tuition/prices/{cid}", json=new_price, headers=admin).json()["total"] == 2_000_000
    assert client.post("/tuition", json=body, headers=admin).json()["amount"] == 2_000_000
    rows = client.get("/tuition?limit=200", headers=admin).json()
    assert next(r for r in rows if r["id"] == discounted["id"])["amount"] == A1_PRICE * 0.8


def test_class_without_price_and_promo_management(client, admin):
    made = client.post("/classes", json={"code": "MOI-1", "name": "Lớp mới"}, headers=admin).json()
    sid = user_id(client, admin, "hv03")
    body = {"student_id": sid, "class_id": made["id"], "due_date": "2030-01-31"}
    missing = client.post("/tuition", json=body, headers=admin)
    assert missing.status_code == 400 and "giá niêm yết" in missing.json()["detail"]
    prices = client.get("/tuition/prices", headers=admin).json()
    assert next(p for p in prices if p["class_code"] == "MOI-1")["total"] is None

    promo = client.post("/tuition/promos", json={"code": "tet25", "percent": 25}, headers=admin)
    assert promo.status_code == 201 and promo.json()["code"] == "TET25"
    assert client.post("/tuition/promos", json={"code": "TET25", "percent": 5}, headers=admin).status_code == 409
    off = client.patch(f"/tuition/promos/{promo.json()['id']}", json={"is_active": False}, headers=admin)
    assert off.json()["is_active"] is False
    cid = class_id(client, admin)
    assert client.get(f"/tuition/quote?class_id={cid}&promo_code=TET25", headers=admin).status_code == 400


def test_pricing_is_admin_only(client, teacher, student, parent):
    for headers in (teacher, student, parent):
        assert client.get("/tuition/prices", headers=headers).status_code == 403
        assert client.get("/tuition/promos", headers=headers).status_code == 403
        assert client.get("/tuition/quote?class_id=1", headers=headers).status_code == 403


def test_bank_notice_reconciliation(client, admin, parent):
    rec = _new_record(client, admin)
    assert rec["transfer_code"] == f"HP{rec['id']}"
    notices = [
        {"amount": rec["amount"], "content": f"hp {rec['id']} dong hoc phi"},  # đúng
        {"amount": 1000, "content": rec["transfer_code"]},  # đã đóng ở dòng trên
        {"amount": 1000, "content": "HP999999"},
        {"amount": 1000, "content": "chuyen khoan khong ma"},
    ]
    for body in notices:
        assert client.post("/tuition/bank-notices", json=body, headers=admin).status_code == 201
    before = next(r for r in client.get("/tuition?limit=200", headers=admin).json() if r["id"] == rec["id"])
    assert before["status"] == "unpaid"  # chỉ đổi khi đến giờ quét hoặc bấm quét
    done = client.post("/tuition/reconcile", headers=admin).json()
    assert done["processed"] == 4 and done["paid"] == 1
    after = next(r for r in client.get("/tuition?limit=200", headers=admin).json() if r["id"] == rec["id"])
    assert after["status"] == "paid"
    results = {n["content"]: n["result"] for n in client.get("/tuition/bank-notices", headers=admin).json()}
    assert results[rec["transfer_code"]] == "already_paid"
    assert results["HP999999"] == "not_found" and results["chuyen khoan khong ma"] == "not_found"
    assert client.post("/tuition/reconcile", headers=admin).json()["processed"] == 0
    assert client.post("/tuition/reconcile", headers=parent).status_code == 403


def test_wrong_amount_is_not_marked_paid(client, admin):
    rec = _new_record(client, admin)
    client.post("/tuition/bank-notices", json={"amount": rec["amount"] - 1, "content": rec["transfer_code"]}, headers=admin)
    assert client.post("/tuition/reconcile", headers=admin).json()["paid"] == 0
    assert client.get("/tuition/bank-notices", headers=admin).json()[0]["result"] == "wrong_amount"


def test_scheduler_runs_each_job_once_per_day_in_window():
    ran = []
    job = scheduler.Job("thử", dt.time(8, 30), ran.append)
    at = lambda h, m, day=1: dt.datetime(2026, 12, day, h, m, tzinfo=VIETNAM)
    for moment in (at(8, 29), at(8, 30), at(8, 45), at(9, 31), at(8, 30, 2)):
        asyncio.run(scheduler.run_due([job], moment))
    assert ran == [dt.date(2026, 12, 1), dt.date(2026, 12, 2)]
    assert VIETNAM.utcoffset(dt.datetime(2026, 7, 1)) == dt.timedelta(hours=7)


def test_tuition_edit_requires_admin(client, admin, teacher, student, parent):
    rec = _new_record(client, admin)
    for headers in (teacher, student, parent):
        assert client.patch(f"/tuition/{rec['id']}", json={"amount": 1}, headers=headers).status_code == 403
        assert client.delete(f"/tuition/{rec['id']}", headers=headers).status_code == 403
