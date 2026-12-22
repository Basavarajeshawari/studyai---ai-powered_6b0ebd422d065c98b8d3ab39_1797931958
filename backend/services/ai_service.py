"""Groq AI integration and Pydantic response validation for StudyAI."""

import json
import re
from typing import Any, Optional
import httpx
from groq import Groq
from pydantic import BaseModel, ValidationError
from config import Config
from services.schemas import (
    FlashcardsResponse,
    QuizResponse,
    StudyScheduleResponse,
    SummaryResponse,
)


class AIServiceError(Exception):
    """Raised when Groq API fails or returns invalid structured output."""


class AIService:
    """Wrapper around Groq chat completions with strict JSON schema validation."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key if api_key is not None else Config.GROQ_API_KEY
        self.model = model or Config.GROQ_MODEL
        self._client: Optional[Groq] = None

    def _get_client(self) -> Groq:
        if not self.api_key or self.api_key == "your_groq_api_key_here":
            raise AIServiceError(
                "GROQ_API_KEY is not configured. Please set it in backend/.env."
            )
        if self._client is None:
            self._client = Groq(
                api_key=self.api_key,
                http_client=httpx.Client(timeout=60.0),
            )
        return self._client

    @staticmethod
    def _extract_json(raw_content: str) -> dict[str, Any]:
        """Parse JSON from model output, stripping markdown fences if present."""
        text = (raw_content or "").strip()
        if not text:
            raise AIServiceError("AI returned an empty response.")

        fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
        if fence_match:
            text = fence_match.group(1)
        elif "{" in text:
            text = text[text.find("{") :]

        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            try:
                parsed, _ = json.JSONDecoder().raw_decode(text)
            except json.JSONDecodeError:
                raise AIServiceError(f"AI returned invalid JSON: {exc}") from exc

        if not isinstance(parsed, dict):
            raise AIServiceError("AI response JSON must be an object.")
        return parsed

    def _generate_validated(
        self, system_prompt: str, user_prompt: str, schema_cls: type[BaseModel]
    ) -> dict[str, Any]:
        client = self._get_client()
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        try:
            completion = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.3,
                response_format={"type": "json_object"},
            )
            content = completion.choices[0].message.content
        except Exception as exc:
            # Groq's strict json_object validator can reject minor trailing tokens; retry without response_format
            if "json_validate_failed" in str(exc):
                try:
                    completion = client.chat.completions.create(
                        model=self.model,
                        messages=messages,
                        temperature=0.2,
                    )
                    content = completion.choices[0].message.content
                except Exception as retry_exc:
                    raise AIServiceError(f"Groq API request failed: {retry_exc}") from retry_exc
            else:
                raise AIServiceError(f"Groq API request failed: {exc}") from exc

        raw_dict = self._extract_json(content)
        try:
            validated = schema_cls.model_validate(raw_dict)
        except ValidationError as exc:
            raise AIServiceError(
                f"AI response failed schema validation: {exc}"
            ) from exc
        return validated.model_dump()

    def generate_summary(self, material_text: str, title: str = "") -> dict[str, Any]:
        """Generate a structured study summary from material text."""
        system_prompt = (
            "You are an expert academic tutor. Return ONLY a valid JSON object with keys: "
            "topic_overview (string), key_concepts (list of strings), "
            "definitions (list of {term, definition}), core_principles (list of strings), "
            "quick_revision_points (list of strings)."
        )
        user_prompt = (
            f"Title: {title or 'Study Material'}\n\n"
            f"Material:\n{material_text[:14000]}\n\n"
            "Generate a clear, concise, structured study summary."
        )
        return self._generate_validated(system_prompt, user_prompt, SummaryResponse)

    def generate_flashcards(
        self, material_text: str, count: int = 8, title: str = ""
    ) -> dict[str, Any]:
        """Generate interactive flashcards with topic and difficulty."""
        safe_count = max(3, min(int(count), 20))
        system_prompt = (
            "You are an expert educator creating study flashcards. Return ONLY a valid JSON object "
            'with key "flashcards", a list of objects each having: '
            'id (string like "fc-1"), question (string), answer (string), '
            'topic (string), difficulty ("easy" | "medium" | "hard").'
        )
        user_prompt = (
            f"Title: {title or 'Study Material'}\n"
            f"Generate exactly {safe_count} flashcards covering the key topics in this material:\n\n"
            f"{material_text[:14000]}"
        )
        return self._generate_validated(system_prompt, user_prompt, FlashcardsResponse)

    def generate_quiz(
        self,
        material_text: str,
        question_type: str = "MCQ",
        num_questions: int = 5,
        title: str = "",
    ) -> dict[str, Any]:
        """Generate a quiz of MCQ, True/False, or Short Answer questions."""
        safe_count = max(1, min(int(num_questions), 20))
        normalized_type = question_type if question_type in {"MCQ", "True/False", "Short Answer"} else "MCQ"

        system_prompt = (
            "You are an expert assessment designer. Return ONLY a valid JSON object "
            'with key "questions", a list of objects each having: '
            'id (string like "q-1"), question (string), '
            f'question_type ("{normalized_type}"), '
            "options (list of 4 strings for MCQ, [\"True\", \"False\"] for True/False, [] for Short Answer), "
            "correct_answer (string matching one option for MCQ/True/False, or concise ideal answer for Short Answer), "
            "explanation (string explaining why), topic (short topic label)."
        )
        user_prompt = (
            f"Title: {title or 'Study Material'}\n"
            f"Create exactly {safe_count} {normalized_type} questions from this material:\n\n"
            f"{material_text[:14000]}"
        )
        return self._generate_validated(system_prompt, user_prompt, QuizResponse)

    def evaluate_quiz(
        self, questions: list[dict[str, Any]], user_answers: dict[str, str]
    ) -> dict[str, Any]:
        """Score submitted quiz answers, return explanations, and detect weak topics."""
        results = []
        correct_count = 0
        topic_stats: dict[str, dict[str, int]] = {}

        for q in questions:
            qid = q["id"]
            topic = q.get("topic", "General")
            topic_stats.setdefault(topic, {"total": 0, "correct": 0})
            topic_stats[topic]["total"] += 1

            user_ans = (user_answers.get(qid) or "").strip()
            correct_ans = (q.get("correct_answer") or "").strip()
            q_type = q.get("question_type", "MCQ")

            if q_type in {"MCQ", "True/False"}:
                is_correct = user_ans.lower() == correct_ans.lower()
            else:
                # Keyword overlap check for Short Answer so it works reliably offline/online
                expected_words = {
                    w for w in re.findall(r"\w+", correct_ans.lower()) if len(w) > 2
                }
                user_words = set(re.findall(r"\w+", user_ans.lower()))
                if not expected_words:
                    is_correct = user_ans.lower() == correct_ans.lower()
                else:
                    overlap = len(expected_words & user_words) / len(expected_words)
                    is_correct = overlap >= 0.5

            if is_correct:
                correct_count += 1
                topic_stats[topic]["correct"] += 1

            results.append(
                {
                    "question_id": qid,
                    "question": q["question"],
                    "topic": topic,
                    "user_answer": user_ans,
                    "correct_answer": correct_ans,
                    "is_correct": is_correct,
                    "explanation": q.get("explanation", ""),
                }
            )

        total = len(questions)
        score_percent = round((correct_count / total) * 100, 1) if total else 0.0
        weak_topics = [
            topic
            for topic, stats in topic_stats.items()
            if stats["total"] > 0 and (stats["correct"] / stats["total"]) < 0.7
        ]

        return {
            "total_questions": total,
            "correct_count": correct_count,
            "score_percent": score_percent,
            "weak_topics": weak_topics,
            "results": results,
        }

    def generate_study_schedule(
        self,
        material_text: str,
        weak_topics: list[str],
        average_score: Optional[float] = None,
        exam_date: Optional[str] = None,
        title: str = "",
    ) -> dict[str, Any]:
        """Generate a personalized 7-day study schedule."""
        system_prompt = (
            "You are an academic study coach. Return ONLY a valid JSON object with keys: "
            "exam_date (string or null), overview (string), "
            "days (list of EXACTLY 7 objects for day 1 to 7, each with: "
            "day (int 1-7), title (string), focus_topics (list of strings), "
            "tasks (list of strings), estimated_minutes (int between 20 and 240))."
        )
        weak_str = ", ".join(weak_topics) if weak_topics else "None identified yet"
        score_str = f"{average_score}%" if average_score is not None else "No quizzes taken yet"
        user_prompt = (
            f"Material Title: {title or 'Study Material'}\n"
            f"Weak Topics to Prioritize: {weak_str}\n"
            f"Recent Quiz Average: {score_str}\n"
            f"Target Exam Date: {exam_date or 'Not specified'}\n\n"
            f"Material Excerpt:\n{material_text[:10000]}\n\n"
            "Create a practical 7-day study plan that prioritizes weak topics early and includes active recall and revision."
        )
        return self._generate_validated(system_prompt, user_prompt, StudyScheduleResponse)
