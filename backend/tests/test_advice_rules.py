"""Quy tắc gợi ý theo buổi học (bảng nội bộ) và việc đưa chúng vào gợi ý hành động."""
import asyncio

from app.config import settings
from app.models import AttendanceStatus
from app.services import advice_rules, gemini, insights_ai
from app.services.insights import evaluate

P, L, A = AttendanceStatus.present, AttendanceStatus.late, AttendanceStatus.absent


def test_session_types_follow_course_length():
    kinds = [advice_rules.session_type(i, 10) for i in range(1, 11)]
    assert kinds[0] == "orientation" and kinds[4] == "midterm" and kinds[9] == "final"
    assert kinds[3] == "review" and kinds[8] == "review" and kinds[1] == "regular"


def test_missing_midterm_outranks_missing_a_regular_session():
    item = evaluate(1, "A", [P, P, P, P, A, A], [8, 8, 8])
    log = [(1, P), (2, P), (3, P), (4, P), (5, A), (6, A)]
    matches = advice_rules.retrieve(item, log, total=10)
    assert matches[0].rule_id == "vang_giua_khoa" and "buổi 5" in matches[0].basis
    assert "vang_buoi_thuong" in [m.rule_id for m in matches]
    text = insights_ai.advice_from_rules(item, matches).splitlines()
    assert len(text) == 3 and text[0] == f"- {matches[0].text}"


def test_same_situation_gives_same_advice_and_prompt_carries_rules(monkeypatch):
    item = evaluate(1, "Tên Bí Mật", [P, P, A, A], [4])
    matches = advice_rules.retrieve(item, [(1, P), (2, P), (3, A), (4, A)], total=24)
    again = advice_rules.retrieve(item, [(1, P), (2, P), (3, A), (4, A)], total=24)
    assert [m.rule_id for m in matches] == [m.rule_id for m in again]

    prompts = []

    async def fake(prompt, timeout=30, generation_config=None):
        prompts.append((prompt, generation_config))
        return "- một\n- hai\n- ba"

    monkeypatch.setattr(settings, "gemini_api_key", "khoa-gia")
    monkeypatch.setattr(gemini, "generate_text_async", fake)
    content, provider = asyncio.run(insights_ai.generate_advice(item, matches))
    assert provider == "gemini" and content.startswith("- một")
    prompt, config = prompts[0]
    assert matches[0].text in prompt and "Tên Bí Mật" not in prompt and config == {"temperature": 0.2}


def test_advice_endpoint_returns_sources(client, admin, teacher):
    classes = client.get("/classes", headers=teacher).json()
    for c in classes:
        risky = [r for r in client.get(f"/ai/risk?class_id={c['id']}", headers=teacher).json() if r["reasons"]]
        if risky:
            break
    out = client.post(
        "/ai/risk/advice", json={"class_id": c["id"], "student_id": risky[0]["student_id"]}, headers=teacher
    ).json()
    assert out["sources"] and out["content"].count("\n- ") == 2
