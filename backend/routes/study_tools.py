"""Endpoints for AI summaries, flashcards, quizzes, and 7-day study schedules."""

import uuid
from flask import Blueprint, current_app, jsonify, request
from services.ai_service import AIServiceError
from services.storage_service import StorageError

study_tools_bp = Blueprint("study_tools", __name__, url_prefix="/api")


def _get_material_or_404(material_id: str):
    storage = current_app.extensions["storage_service"]
    if not material_id:
        return None, (jsonify({"error": "material_id is required."}), 400)
    material = storage.get_record("materials", material_id)
    if not material:
        return None, (jsonify({"error": f"Material '{material_id}' not found."}), 404)
    return material, None


@study_tools_bp.route("/summaries/generate", methods=["POST"])
def generate_summary():
    """Generate and persist a structured summary for a material."""
    payload = request.get_json(silent=True) or {}
    material, err_resp = _get_material_or_404(payload.get("material_id", ""))
    if err_resp:
        return err_resp

    ai_service = current_app.extensions["ai_service"]
    storage = current_app.extensions["storage_service"]

    try:
        summary_data = ai_service.generate_summary(
            material["text"], title=material.get("title", "")
        )
        summary_id = f"sum-{uuid.uuid4().hex[:8]}"
        saved = storage.save_record(
            "summaries",
            summary_id,
            {
                "material_id": material["id"],
                "material_title": material.get("title", ""),
                **summary_data,
            },
        )
        return jsonify({"summary": saved}), 201
    except AIServiceError as exc:
        return jsonify({"error": str(exc)}), 502
    except StorageError as exc:
        return jsonify({"error": str(exc)}), 500


@study_tools_bp.route("/summaries", methods=["GET"])
def list_summaries():
    """List saved summaries, optionally filtered by material_id."""
    storage = current_app.extensions["storage_service"]
    material_id = request.args.get("material_id")
    return jsonify({"summaries": storage.list_records("summaries", material_id)}), 200


@study_tools_bp.route("/flashcards/generate", methods=["POST"])
def generate_flashcards():
    """Generate and persist flashcards for a material."""
    payload = request.get_json(silent=True) or {}
    material, err_resp = _get_material_or_404(payload.get("material_id", ""))
    if err_resp:
        return err_resp

    count = payload.get("count", 8)
    ai_service = current_app.extensions["ai_service"]
    storage = current_app.extensions["storage_service"]

    try:
        cards_data = ai_service.generate_flashcards(
            material["text"], count=count, title=material.get("title", "")
        )
        set_id = f"fcset-{uuid.uuid4().hex[:8]}"
        saved = storage.save_record(
            "flashcards",
            set_id,
            {
                "material_id": material["id"],
                "material_title": material.get("title", ""),
                "flashcards": cards_data["flashcards"],
            },
        )
        return jsonify({"flashcard_set": saved}), 201
    except AIServiceError as exc:
        return jsonify({"error": str(exc)}), 502
    except StorageError as exc:
        return jsonify({"error": str(exc)}), 500


@study_tools_bp.route("/flashcards", methods=["GET"])
def list_flashcards():
    """List saved flashcard sets, optionally filtered by material_id."""
    storage = current_app.extensions["storage_service"]
    material_id = request.args.get("material_id")
    return jsonify({"flashcard_sets": storage.list_records("flashcards", material_id)}), 200


@study_tools_bp.route("/quizzes/generate", methods=["POST"])
def generate_quiz():
    """Generate and persist a quiz for a material."""
    payload = request.get_json(silent=True) or {}
    material, err_resp = _get_material_or_404(payload.get("material_id", ""))
    if err_resp:
        return err_resp

    question_type = payload.get("question_type", "MCQ")
    num_questions = payload.get("num_questions", 5)
    ai_service = current_app.extensions["ai_service"]
    storage = current_app.extensions["storage_service"]

    try:
        quiz_data = ai_service.generate_quiz(
            material["text"],
            question_type=question_type,
            num_questions=num_questions,
            title=material.get("title", ""),
        )
        quiz_id = f"quiz-{uuid.uuid4().hex[:8]}"
        saved = storage.save_record(
            "quizzes",
            quiz_id,
            {
                "material_id": material["id"],
                "material_title": material.get("title", ""),
                "question_type": question_type,
                "num_questions": len(quiz_data["questions"]),
                "questions": quiz_data["questions"],
            },
        )
        return jsonify({"quiz": saved}), 201
    except AIServiceError as exc:
        return jsonify({"error": str(exc)}), 502
    except StorageError as exc:
        return jsonify({"error": str(exc)}), 500


@study_tools_bp.route("/quizzes", methods=["GET"])
def list_quizzes():
    """List saved quizzes, optionally filtered by material_id."""
    storage = current_app.extensions["storage_service"]
    material_id = request.args.get("material_id")
    return jsonify({"quizzes": storage.list_records("quizzes", material_id)}), 200


@study_tools_bp.route("/quizzes/submit", methods=["POST"])
def submit_quiz():
    """Evaluate quiz answers, store the attempt, and return explanations + weak topics."""
    payload = request.get_json(silent=True) or {}
    quiz_id = payload.get("quiz_id", "")
    user_answers = payload.get("answers") or {}
    if not quiz_id:
        return jsonify({"error": "quiz_id is required."}), 400
    if not isinstance(user_answers, dict):
        return jsonify({"error": "answers must be a JSON object mapping question_id to answer."}), 400

    storage = current_app.extensions["storage_service"]
    ai_service = current_app.extensions["ai_service"]

    quiz = storage.get_record("quizzes", quiz_id)
    if not quiz:
        return jsonify({"error": f"Quiz '{quiz_id}' not found."}), 404

    evaluation = ai_service.evaluate_quiz(quiz["questions"], user_answers)
    attempt_id = f"att-{uuid.uuid4().hex[:8]}"
    saved_attempt = storage.save_record(
        "quiz_attempts",
        attempt_id,
        {
            "quiz_id": quiz_id,
            "material_id": quiz.get("material_id", ""),
            "material_title": quiz.get("material_title", ""),
            "question_type": quiz.get("question_type", "MCQ"),
            **evaluation,
        },
    )
    return jsonify({"attempt": saved_attempt}), 201


@study_tools_bp.route("/schedules/generate", methods=["POST"])
def generate_schedule():
    """Generate a personalized 7-day study schedule using material, weak topics, and exam date."""
    payload = request.get_json(silent=True) or {}
    material, err_resp = _get_material_or_404(payload.get("material_id", ""))
    if err_resp:
        return err_resp

    exam_date = payload.get("exam_date") or None
    storage = current_app.extensions["storage_service"]
    ai_service = current_app.extensions["ai_service"]

    analytics = storage.get_analytics(material_id=material["id"])
    weak_topics = [item["topic"] for item in analytics.get("weak_topics", [])]
    avg_score = analytics.get("average_score") if analytics.get("total_quizzes_taken") else None

    try:
        schedule_data = ai_service.generate_study_schedule(
            material_text=material["text"],
            weak_topics=weak_topics,
            average_score=avg_score,
            exam_date=exam_date,
            title=material.get("title", ""),
        )
        schedule_id = f"sch-{uuid.uuid4().hex[:8]}"
        saved = storage.save_record(
            "schedules",
            schedule_id,
            {
                "material_id": material["id"],
                "material_title": material.get("title", ""),
                "weak_topics_targeted": weak_topics,
                **schedule_data,
            },
        )
        return jsonify({"schedule": saved}), 201
    except AIServiceError as exc:
        return jsonify({"error": str(exc)}), 502
    except StorageError as exc:
        return jsonify({"error": str(exc)}), 500


@study_tools_bp.route("/schedules", methods=["GET"])
def list_schedules():
    """List saved study schedules, optionally filtered by material_id."""
    storage = current_app.extensions["storage_service"]
    material_id = request.args.get("material_id")
    return jsonify({"schedules": storage.list_records("schedules", material_id)}), 200
