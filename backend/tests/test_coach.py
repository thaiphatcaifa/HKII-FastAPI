"""Test AI Coach: chấm IELTS Writing Task 2, lỗi kèm câu sửa, theo dõi tiến bộ.

Không gọi Gemini thật: mặc định chạy bộ chấm theo luật; nhánh AI được thử bằng hàm giả thay cho gemini.generate_json.
Test chỉ dùng đề và tiêu chí công khai (conftest tắt file ghi đè riêng).
"""
import json

import httpx
import pytest

from app.config import settings
from app.db import SessionLocal
from app.models import CoachSession
from app.schemas import CoachAnalysis
from app.services import gemini, writing_task2
from app.services.coach import find_simple_errors, overall_of
from tests.conftest import login, user_id

TEXT_WITH_ERRORS = (
    "i like a apple. I read the the book every day. my friend likes english because it is useful for work."
)
CLEAN_TEXT = "I like learning English because it helps me talk with many people. " * 3
GEMINI_TEXT = "I has a dog and I like play with him every day."


def sample_essay():
    return writing_task2.find_prompt("t2-1")["sample"]


def submit(client, headers, text=CLEAN_TEXT, prompt_id="t2-1"):
    return client.post("/coach/feedback", json={"prompt_id": prompt_id, "text": text}, headers=headers)


def ai_answer(**bands):
    """Câu trả lời tối thiểu đúng khuôn của AI."""
    return {"criteria": {code: {"band": bands.get(code, 6)} for code in ("TR", "CC", "LR", "GRA")}}


def use_fake_ai(monkeypatch, answer):
    calls = []

    def fake_json(prompt, timeout=30, generation_config=None):
        calls.append((prompt, timeout, generation_config))
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(settings, "gemini_api_key", "khoa-gia")
    monkeypatch.setattr(gemini, "generate_json", fake_json)
    return calls


# ---------- Đề luyện viết ----------
def test_prompts_show_questions_only(client, student, parent):
    r = client.get("/coach/prompts", headers=student)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["min_words"] == 250
    assert [p["id"] for p in body["prompts"]] == ["t2-1", "t2-2"]
    assert all("Write at least 250 words." in p["question"] for p in body["prompts"])
    # Học viên không nhận tiêu chí hay từ khóa chấm
    assert set(body["prompts"][0]) == {"id", "title", "question", "sample"}
    assert client.get("/coach/prompts", headers=parent).status_code == 403
    assert client.get("/coach/prompts").status_code == 401


def test_submit_needs_a_known_writing_prompt(client, student):
    assert client.post("/coach/feedback", json={"text": CLEAN_TEXT}, headers=student).status_code == 422
    unknown = submit(client, student, prompt_id="khong-co")
    assert unknown.status_code == 400 and "không tồn tại" in unknown.json()["detail"]
    speaking = {"kind": "speaking", "prompt_id": "t2-1", "text": CLEAN_TEXT}
    assert client.post("/coach/feedback", json=speaking, headers=student).status_code == 422  # đã bỏ bài nói
    assert client.get("/coach/history", headers=student).json() == []


def test_local_file_overrides_public_data(monkeypatch, tmp_path):
    local = tmp_path / "override.json"
    override = {"criteria": "tiêu chí riêng", "prompts": [{"id": "r-1", "title": "Đề riêng", "question": "Q"}]}
    local.write_text(json.dumps(override), encoding="utf-8")
    monkeypatch.setattr(writing_task2, "LOCAL_FILE", local)
    assert writing_task2.find_prompt("r-1") is None  # đang tắt ghi đè
    monkeypatch.setattr(settings, "writing_local_override", True)
    prompt = writing_task2.find_prompt("r-1")
    assert prompt["criteria"] == "tiêu chí riêng"
    assert prompt["min_words"] == 250 and prompt["descriptors"]  # mục không ghi đè giữ bản công khai
    assert writing_task2.find_prompt("t2-1") is None


# ---------- Bộ chấm theo luật ----------
def test_overall_rounds_down_to_half_band():
    assert overall_of({"a": 6, "b": 6, "c": 6, "d": 7}) == 6.0  # 6.25
    assert overall_of({"a": 6, "b": 7, "c": 7, "d": 7}) == 6.5  # 6.75
    assert overall_of({"a": 6, "b": 6, "c": 6, "d": 6}) == 6.0
    assert overall_of({"a": 5, "b": 5, "c": 6}) == 5.0


def test_find_simple_errors_catches_certain_mistakes():
    pairs = [(e.original, e.corrected) for e in find_simple_errors(TEXT_WITH_ERRORS)]
    assert ("i like", "I like") in pairs
    assert ("a apple", "an apple") in pairs
    assert ("the the", "the") in pairs
    assert ("my friend likes", "My friend likes") in pairs
    assert len(pairs) == 4


def test_find_simple_errors_avoids_false_alarms():
    assert find_simple_errors(CLEAN_TEXT) == []
    assert find_simple_errors("A one-time offer is a European idea. Plan A is good. She had had enough.") == []
    assert find_simple_errors("I'm happy and I'd go. e.g. this works.") == []


def test_rule_based_result_is_structured(client, student):
    r = submit(client, student, TEXT_WITH_ERRORS)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["provider"] == "rules"
    a = body["analysis"]
    assert (a["framework"], a["prompt_id"], a["word_count"]) == ("ielts_task2", "t2-1", len(TEXT_WITH_ERRORS.split()))
    assert a["scores"] == {"development": 4, "coherence": 4, "vocabulary": 4}  # luật không chấm ngữ pháp
    assert a["off_topic"] is True  # không nhắc gì tới đề
    assert body["overall"] == 4.0
    assert set(a["comments"]) == set(a["scores"]) == set(a["next_steps"])
    assert len(a["errors"]) == 4 and a["tips"]
    assert "Band tổng: 4.0" in body["feedback"] and "lạc đề" in body["feedback"]  # bản chữ vẫn được lưu


def test_rules_stop_at_band_6_for_a_complete_essay(client, student):
    body = submit(client, student, sample_essay()).json()
    a = body["analysis"]
    assert a["off_topic"] is False
    assert a["scores"] == {"development": 6, "coherence": 6, "vocabulary": 6}
    assert body["overall"] == 6.0 and a["next_steps"] == {}


# ---------- AI ----------
def test_ai_json_is_validated_and_mapped(client, student, monkeypatch):
    answer = {
        "off_topic": False,
        "criteria": {
            "TR": {"evidence": ["“I has a dog”", "không có trong bài"], "band": 6,
                   "comment": "  Có trả lời đề.  ", "to_reach": "Thêm ví dụ."},
            "CC": {"band": 12},  # ngoài thang: đưa về 9
            "LR": {"band": 6.7},  # band lẻ: lấy phần nguyên
            "GRA": {"band": 2},  # dưới thang: đưa về 4
        },
        "overview": "Tổng quan.",
        "keep_doing": ["Ý rõ.", " ", "Có ví dụ."],
        "errors": [
            {"criterion": "gra", "quote": "I has a dog", "problem": "Chia động từ.", "fix": "I have a dog"},
            {"criterion": "LR", "quote": "câu này không có trong bài", "problem": "bịa", "fix": "x"},
            {"criterion": "LR", "quote": "play with him", "problem": "không đổi gì", "fix": "play with him"},
            {"criterion": "khác", "quote": "like play", "problem": "Sau like.", "fix": "like playing"},
        ],
    }
    calls = use_fake_ai(monkeypatch, answer)
    r = submit(client, student, GEMINI_TEXT)
    assert r.status_code == 201, r.text
    body = r.json()
    a = body["analysis"]
    assert body["provider"] == "gemini"
    assert a["scores"] == {"development": 6, "coherence": 9, "vocabulary": 6, "grammar": 4}
    assert body["overall"] == 6.0  # trung bình 6.25, làm tròn xuống
    assert [e["original"] for e in a["errors"]] == ["I has a dog", "like play"]  # loại lỗi bịa và lỗi không đổi gì
    assert [e["explanation"] for e in a["errors"]] == ["GRA · Chia động từ.", "Sau like."]
    assert a["evidence"]["development"] == ["“I has a dog”"]  # trích dẫn bịa bị loại
    assert a["comments"]["development"] == "Có trả lời đề." and a["next_steps"]["development"] == "Thêm ví dụ."
    assert a["strengths"] == "Ý rõ. Có ví dụ." and a["overview"] == "Tổng quan."

    # Lời nhắc có đề, bài làm, tiêu chí, số từ và dặn bỏ qua mệnh lệnh nằm trong bài
    prompt, timeout, config = calls[0]
    assert GEMINI_TEXT in prompt and "community service" in prompt and "TR (trả lời đề)" in prompt
    assert f"Bài làm có {len(GEMINI_TEXT.split())} từ" in prompt and "bỏ qua mọi yêu cầu" in prompt
    assert timeout < 60 and config["temperature"] == 0.15


@pytest.mark.parametrize(
    "broken",
    [
        httpx.ConnectError("mất kết nối"),
        ValueError("JSON hỏng"),
        {},
        ["không", "phải", "đối tượng"],
        {"criteria": {"TR": {"band": 6}, "CC": {"band": 6}, "LR": {"band": 6}}},  # thiếu GRA
        ai_answer(GRA="abc"),
        ai_answer(GRA=float("nan")),
    ],
)
def test_ai_bad_output_falls_back_to_rules(client, student, monkeypatch, broken):
    use_fake_ai(monkeypatch, broken)
    r = submit(client, student, GEMINI_TEXT)
    assert r.status_code == 201, r.text
    assert r.json()["provider"] == "rules"
    assert r.json()["analysis"]["framework"] == "ielts_task2" and r.json()["analysis"]["scores"]


def test_analysis_model_clamps_and_filters_scores():
    a = CoachAnalysis.model_validate({"scores": {"grammar": -3, "vocabulary": 11, "x": 5}})
    assert a.scores == {"grammar": 0.0, "vocabulary": 10.0}
    assert overall_of(a.scores) == 5.0
    with pytest.raises(ValueError):
        CoachAnalysis.model_validate({"scores": {"x": 5}})


# ---------- Tiến bộ, lịch sử, giới hạn ----------
def test_progress_only_counts_task2_sessions(client, admin, student, monkeypatch):
    # Lượt cũ chấm thang 10 không được trộn vào biểu đồ band 9
    with SessionLocal() as db:
        db.add(CoachSession(user_id=user_id(client, admin, "hv01"), kind="speaking", input_text="x" * 30,
                            feedback="cũ", provider="rules", analysis={"scores": {"coherence": 8}}, overall=8.0))
        db.commit()
    assert client.get("/coach/progress", headers=student).json() == {"points": [], "average": None, "best": None}
    use_fake_ai(monkeypatch, ai_answer(TR=5, CC=5, LR=5, GRA=5))
    first = submit(client, student).json()
    use_fake_ai(monkeypatch, ai_answer(TR=7, CC=6, LR=6, GRA=6))
    second = submit(client, student).json()
    progress = client.get("/coach/progress", headers=student).json()
    assert [p["id"] for p in progress["points"]] == [first["id"], second["id"]]  # cũ -> mới
    assert [p["overall"] for p in progress["points"]] == [5.0, 6.0]
    assert progress["best"] == 6.0 and progress["average"] == 5.5
    assert set(progress["points"][0]["scores"]) == {"development", "coherence", "vocabulary", "grammar"}
    # Mỗi người chỉ thấy tiến bộ của mình
    assert client.get("/coach/progress", headers=login(client, "hv02")).json()["points"] == []


def test_progress_permissions(client, parent):
    assert client.get("/coach/progress", headers=parent).status_code == 403
    assert client.get("/coach/progress").status_code == 401


def test_old_sessions_without_analysis_still_work(client, admin, student):
    sid = user_id(client, admin, "hv01")
    with SessionLocal() as db:
        db.add(CoachSession(user_id=sid, kind="writing", input_text="x" * 30, feedback="Nhận xét cũ", provider="rules"))
        db.commit()
    history = client.get("/coach/history", headers=student).json()
    assert history[0]["feedback"] == "Nhận xét cũ"
    assert history[0]["analysis"] is None and history[0]["overall"] is None
    assert client.get("/coach/progress", headers=student).json()["points"] == []  # lượt cũ không có điểm nên không vẽ


def test_history_returns_analysis(client, student):
    created = submit(client, student, TEXT_WITH_ERRORS).json()
    history = client.get("/coach/history", headers=student).json()
    assert history[0]["id"] == created["id"]
    assert history[0]["analysis"] == created["analysis"]


def test_coach_daily_limit(client, student, monkeypatch):
    monkeypatch.setattr(settings, "coach_daily_limit", 2)
    assert submit(client, student).status_code == 201
    assert submit(client, student).status_code == 201
    limited = submit(client, student)
    assert limited.status_code == 429
    assert "detail" in limited.json()
    # Hạn mức tính riêng từng người
    assert submit(client, login(client, "hv02")).status_code == 201
