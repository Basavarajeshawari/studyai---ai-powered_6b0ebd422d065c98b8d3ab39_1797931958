"""End-to-end API and service tests for StudyAI."""

import io
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from services.ai_service import AIService, AIServiceError
from services.storage_service import StorageService


class MockAIService(AIService):
    """Deterministic AI service mock for testing routes and storage without Groq network calls."""

    def __init__(self):
        super().__init__(api_key="test-key", model="openai/gpt-oss-120b")

    def generate_summary(self, material_text: str, title: str = ""):
        return {
            "topic_overview": "Overview of operating system deadlocks and prevention strategies.",
            "key_concepts": ["Mutual Exclusion", "Hold and Wait", "Circular Wait"],
            "definitions": [
                {"term": "Deadlock", "definition": "A state where processes wait indefinitely."}
            ],
            "core_principles": ["Break at least one Coffman condition to prevent deadlock."],
            "quick_revision_points": ["Four Coffman conditions must hold simultaneously."],
        }

    def generate_flashcards(self, material_text: str, count: int = 8, title: str = ""):
        return {
            "flashcards": [
                {
                    "id": "fc-1",
                    "question": "What are the four Coffman conditions?",
                    "answer": "Mutual exclusion, hold and wait, no preemption, circular wait.",
                    "topic": "Deadlocks",
                    "difficulty": "medium",
                }
            ]
        }

    def generate_quiz(
        self,
        material_text: str,
        question_type: str = "MCQ",
        num_questions: int = 5,
        title: str = "",
    ):
        return {
            "questions": [
                {
                    "id": "q-1",
                    "question": "Which condition is required for a deadlock?",
                    "question_type": "MCQ",
                    "options": ["Mutual Exclusion", "Paging", "Caching", "Swapping"],
                    "correct_answer": "Mutual Exclusion",
                    "explanation": "Deadlock requires mutual exclusion among resources.",
                    "topic": "Deadlock Conditions",
                },
                {
                    "id": "q-2",
                    "question": "Which algorithm avoids deadlocks by checking safe states?",
                    "question_type": "MCQ",
                    "options": ["Banker's Algorithm", "FIFO", "LRU", "Round Robin"],
                    "correct_answer": "Banker's Algorithm",
                    "explanation": "Banker's Algorithm checks resource allocation safety.",
                    "topic": "Deadlock Avoidance",
                },
            ]
        }

    def generate_study_schedule(
        self,
        material_text: str,
        weak_topics: list[str],
        average_score=None,
        exam_date=None,
        title: str = "",
    ):
        return {
            "exam_date": exam_date,
            "overview": "Focused 7-day plan targeting weak topics first.",
            "days": [
                {
                    "day": d,
                    "title": f"Day {d} Study",
                    "focus_topics": weak_topics or ["Core Concepts"],
                    "tasks": ["Review summary notes", "Practice 5 quiz questions"],
                    "estimated_minutes": 45,
                }
                for d in range(1, 8)
            ],
        }


@pytest.fixture()
def client(tmp_path):
    storage = StorageService(data_dir=tmp_path, firebase_credentials_path="", use_local_fallback=True)
    app = create_app(storage_service=storage, ai_service=MockAIService())
    app.config["TESTING"] = True
    return app.test_client()


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"
    assert data["storage_mode"] == "local_json"


def test_upload_validation_and_txt_file(client):
    bad = client.post("/api/materials/upload", json={"text": "too short"})
    assert bad.status_code == 400

    bad_ext = client.post(
        "/api/materials/upload",
        data={"file": (io.BytesIO(b"hello world"), "notes.exe")},
        content_type="multipart/form-data",
    )
    assert bad_ext.status_code == 400

    ok = client.post(
        "/api/materials/upload",
        data={
            "title": "OS Notes",
            "file": (
                io.BytesIO(b"Deadlock happens when processes wait forever for resources held by each other."),
                "os_notes.txt",
            ),
        },
        content_type="multipart/form-data",
    )
    assert ok.status_code == 201
    mat = ok.get_json()["material"]
    assert mat["id"].startswith("mat-")
    assert mat["word_count"] > 5


def test_full_study_flow_and_analytics(client):
    up = client.post(
        "/api/materials/upload",
        json={
            "title": "Deadlocks",
            "text": "Deadlocks occur when four Coffman conditions hold simultaneously in an operating system.",
        },
    )
    assert up.status_code == 201
    mat_id = up.get_json()["material"]["id"]

    # Summary
    sum_res = client.post("/api/summaries/generate", json={"material_id": mat_id})
    assert sum_res.status_code == 201
    assert "topic_overview" in sum_res.get_json()["summary"]

    # Flashcards
    fc_res = client.post("/api/flashcards/generate", json={"material_id": mat_id, "count": 5})
    assert fc_res.status_code == 201
    assert len(fc_res.get_json()["flashcard_set"]["flashcards"]) == 1

    # Quiz generate + submit (1 right, 1 wrong -> 50% and 1 weak topic)
    qz_res = client.post(
        "/api/quizzes/generate",
        json={"material_id": mat_id, "question_type": "MCQ", "num_questions": 2},
    )
    assert qz_res.status_code == 201
    quiz_id = qz_res.get_json()["quiz"]["id"]

    sub_res = client.post(
        "/api/quizzes/submit",
        json={
            "quiz_id": quiz_id,
            "answers": {"q-1": "Mutual Exclusion", "q-2": "FIFO"},
        },
    )
    assert sub_res.status_code == 201
    attempt = sub_res.get_json()["attempt"]
    assert attempt["score_percent"] == 50.0
    assert "Deadlock Avoidance" in attempt["weak_topics"]

    # Schedule
    sch_res = client.post(
        "/api/schedules/generate",
        json={"material_id": mat_id, "exam_date": "2027-01-15"},
    )
    assert sch_res.status_code == 201
    schedule = sch_res.get_json()["schedule"]
    assert len(schedule["days"]) == 7
    assert "Deadlock Avoidance" in schedule["weak_topics_targeted"]

    # Analytics
    an_res = client.get("/api/analytics")
    assert an_res.status_code == 200
    analytics = an_res.get_json()
    assert analytics["total_materials"] == 1
    assert analytics["total_quizzes_taken"] == 1
    assert analytics["average_score"] == 50.0
    assert analytics["weak_topics"][0]["topic"] == "Deadlock Avoidance"


def test_ai_json_extraction_rejects_invalid_json():
    with pytest.raises(AIServiceError):
        AIService._extract_json("not valid json")
    parsed = AIService._extract_json('```json\n{"ok": true}\n```')
    assert parsed == {"ok": True}
    # Handle extra trailing brace emitted by reasoning models
    parsed_extra = AIService._extract_json('{"ok": true}}')
    assert parsed_extra == {"ok": True}


def test_delete_material_cascade(client):
    up = client.post(
        "/api/materials/upload",
        json={
            "title": "Temp Notes",
            "text": "Temporary study material content long enough to pass validation.",
        },
    )
    assert up.status_code == 201
    mat_id = up.get_json()["material"]["id"]

    client.post("/api/summaries/generate", json={"material_id": mat_id})

    del_res = client.delete(f"/api/materials/{mat_id}")
    assert del_res.status_code == 200
    assert del_res.get_json()["deleted"] is True

    assert client.get(f"/api/materials/{mat_id}").status_code == 404
    assert client.get(f"/api/summaries?material_id={mat_id}").get_json()["summaries"] == []
    assert client.delete(f"/api/materials/{mat_id}").status_code == 404
