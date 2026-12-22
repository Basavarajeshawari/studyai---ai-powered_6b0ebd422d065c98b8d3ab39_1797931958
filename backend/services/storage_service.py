"""Storage manager using Firebase Firestore with automatic local JSON fallback."""

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from config import Config

try:
    import firebase_admin
    from firebase_admin import credentials, firestore
except ImportError:  # pragma: no cover
    firebase_admin = None
    credentials = None
    firestore = None


class StorageError(Exception):
    """Raised when both cloud and fallback storage operations fail."""


class StorageService:
    """Persist and query materials, summaries, flashcards, quizzes, attempts, and schedules."""

    COLLECTIONS = (
        "materials",
        "summaries",
        "flashcards",
        "quizzes",
        "quiz_attempts",
        "schedules",
    )

    def __init__(
        self,
        data_dir: Optional[Path] = None,
        firebase_credentials_path: Optional[str] = None,
        use_local_fallback: Optional[bool] = None,
    ):
        self.data_dir = Path(data_dir or Config.LOCAL_DATA_DIR)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.firebase_credentials_path = (
            firebase_credentials_path
            if firebase_credentials_path is not None
            else Config.FIREBASE_CREDENTIALS_PATH
        )
        self.use_local_fallback = (
            use_local_fallback
            if use_local_fallback is not None
            else Config.USE_LOCAL_STORAGE_FALLBACK
        )
        self._lock = threading.Lock()
        self._db = self._init_firestore()

    def _init_firestore(self):
        if not self.firebase_credentials_path or firebase_admin is None:
            return None
        cred_path = Path(self.firebase_credentials_path)
        if not cred_path.exists():
            return None
        try:
            if not firebase_admin._apps:
                cred = credentials.Certificate(str(cred_path))
                firebase_admin.initialize_app(cred)
            return firestore.client()
        except Exception:
            return None

    @property
    def backend_mode(self) -> str:
        return "firestore" if self._db is not None else "local_json"

    def _json_path(self, collection: str) -> Path:
        return self.data_dir / f"{collection}.json"

    def _read_local(self, collection: str) -> list[dict[str, Any]]:
        path = self._json_path(collection)
        if not path.exists():
            return []
        try:
            with path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
                return data if isinstance(data, list) else []
        except Exception as exc:
            raise StorageError(f"Failed reading local {collection}: {exc}") from exc

    def _write_local(self, collection: str, items: list[dict[str, Any]]) -> None:
        path = self._json_path(collection)
        try:
            with path.open("w", encoding="utf-8") as fh:
                json.dump(items, fh, indent=2, ensure_ascii=False)
        except Exception as exc:
            raise StorageError(f"Failed writing local {collection}: {exc}") from exc

    def save_record(self, collection: str, record_id: str, data: dict[str, Any]) -> dict[str, Any]:
        """Insert or update a record by ID."""
        payload = {
            **data,
            "id": record_id,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        payload.setdefault("created_at", payload["updated_at"])

        if self._db is not None:
            try:
                self._db.collection(collection).document(record_id).set(payload)
                return payload
            except Exception as exc:
                if not self.use_local_fallback:
                    raise StorageError(f"Firestore save failed: {exc}") from exc

        if not self.use_local_fallback:
            raise StorageError("No storage backend available.")

        with self._lock:
            items = self._read_local(collection)
            items = [item for item in items if item.get("id") != record_id]
            items.insert(0, payload)
            self._write_local(collection, items)
        return payload

    def get_record(self, collection: str, record_id: str) -> Optional[dict[str, Any]]:
        """Fetch a single record by ID."""
        if self._db is not None:
            try:
                doc = self._db.collection(collection).document(record_id).get()
                if doc.exists:
                    return doc.to_dict()
            except Exception as exc:
                if not self.use_local_fallback:
                    raise StorageError(f"Firestore read failed: {exc}") from exc

        if not self.use_local_fallback:
            return None

        with self._lock:
            items = self._read_local(collection)
            for item in items:
                if item.get("id") == record_id:
                    return item
        return None

    def list_records(
        self, collection: str, material_id: Optional[str] = None
    ) -> list[dict[str, Any]]:
        """List all records in a collection, optionally filtered by material_id."""
        records: list[dict[str, Any]] = []
        if self._db is not None:
            try:
                query = self._db.collection(collection)
                if material_id:
                    query = query.where("material_id", "==", material_id)
                records = [doc.to_dict() for doc in query.stream()]
                records.sort(key=lambda r: r.get("created_at", ""), reverse=True)
                return records
            except Exception as exc:
                if not self.use_local_fallback:
                    raise StorageError(f"Firestore list failed: {exc}") from exc

        if not self.use_local_fallback:
            return []

        with self._lock:
            records = self._read_local(collection)
        if material_id:
            records = [r for r in records if r.get("material_id") == material_id]
        records.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        return records

    def delete_record(self, collection: str, record_id: str) -> bool:
        """Delete a single record by ID. Returns True if a record was removed."""
        removed = False
        if self._db is not None:
            try:
                doc_ref = self._db.collection(collection).document(record_id)
                if doc_ref.get().exists:
                    doc_ref.delete()
                    removed = True
            except Exception as exc:
                if not self.use_local_fallback:
                    raise StorageError(f"Firestore delete failed: {exc}") from exc

        if self.use_local_fallback:
            with self._lock:
                items = self._read_local(collection)
                filtered = [item for item in items if item.get("id") != record_id]
                if len(filtered) != len(items):
                    self._write_local(collection, filtered)
                    removed = True
        return removed

    def delete_material_cascade(self, material_id: str) -> bool:
        """Delete a material and all generated study data linked to it."""
        if not self.delete_record("materials", material_id):
            return False

        for collection in ("summaries", "flashcards", "quizzes", "quiz_attempts", "schedules"):
            for rec in self.list_records(collection, material_id=material_id):
                if rec.get("id"):
                    self.delete_record(collection, rec["id"])
        return True

    def get_analytics(self, material_id: Optional[str] = None) -> dict[str, Any]:
        """Compute analytics: average score, score trends, quiz history, and weak topics."""
        materials = self.list_records("materials")
        attempts = self.list_records("quiz_attempts", material_id=material_id)
        summaries = self.list_records("summaries", material_id=material_id)
        flashcard_sets = self.list_records("flashcards", material_id=material_id)

        attempts_chrono = sorted(attempts, key=lambda a: a.get("created_at", ""))
        scores = [a.get("score_percent", 0.0) for a in attempts_chrono]
        avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0

        weak_topic_counts: dict[str, int] = {}
        for attempt in attempts_chrono:
            for topic in attempt.get("weak_topics", []):
                weak_topic_counts[topic] = weak_topic_counts.get(topic, 0) + 1

        sorted_weak_topics = [
            {"topic": topic, "occurrences": count}
            for topic, count in sorted(
                weak_topic_counts.items(), key=lambda item: item[1], reverse=True
            )
        ]

        score_trend = [
            {
                "attempt_id": a.get("id"),
                "material_title": a.get("material_title", "Study Material"),
                "score_percent": a.get("score_percent", 0.0),
                "created_at": a.get("created_at"),
            }
            for a in attempts_chrono
        ]

        return {
            "total_materials": len(materials),
            "total_summaries": len(summaries),
            "total_flashcard_sets": len(flashcard_sets),
            "total_quizzes_taken": len(attempts),
            "average_score": avg_score,
            "score_trend": score_trend,
            "weak_topics": sorted_weak_topics,
            "quiz_history": list(reversed(attempts_chrono)),
            "storage_mode": self.backend_mode,
        }
