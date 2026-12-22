"""Pydantic schemas for validating AI-generated study content."""

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


class DefinitionItem(BaseModel):
    term: str = Field(..., min_length=1)
    definition: str = Field(..., min_length=1)


class SummaryResponse(BaseModel):
    topic_overview: str = Field(..., min_length=10)
    key_concepts: list[str] = Field(..., min_length=1)
    definitions: list[DefinitionItem] = Field(..., min_length=1)
    core_principles: list[str] = Field(..., min_length=1)
    quick_revision_points: list[str] = Field(..., min_length=1)


class FlashcardItem(BaseModel):
    id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=3)
    answer: str = Field(..., min_length=1)
    topic: str = Field(..., min_length=1)
    difficulty: Literal["easy", "medium", "hard"] = "medium"

    @field_validator("difficulty", mode="before")
    @classmethod
    def normalize_difficulty(cls, value: str) -> str:
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"easy", "medium", "hard"}:
                return lowered
        return "medium"


class FlashcardsResponse(BaseModel):
    flashcards: list[FlashcardItem] = Field(..., min_length=1)


class QuizQuestion(BaseModel):
    id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=3)
    question_type: Literal["MCQ", "True/False", "Short Answer"]
    options: list[str] = Field(default_factory=list)
    correct_answer: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=3)
    topic: str = Field(..., min_length=1)


class QuizResponse(BaseModel):
    questions: list[QuizQuestion] = Field(..., min_length=1)


class StudyDayPlan(BaseModel):
    day: int = Field(..., ge=1, le=7)
    title: str = Field(..., min_length=2)
    focus_topics: list[str] = Field(..., min_length=1)
    tasks: list[str] = Field(..., min_length=1)
    estimated_minutes: int = Field(..., ge=10, le=600)


class StudyScheduleResponse(BaseModel):
    exam_date: Optional[str] = None
    overview: str = Field(..., min_length=10)
    days: list[StudyDayPlan] = Field(..., min_length=7, max_length=7)
