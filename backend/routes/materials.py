"""Material upload and retrieval endpoints."""

import uuid
from flask import Blueprint, current_app, jsonify, request
from services.file_parser import FileParseError, extract_text_from_bytes, validate_extracted_text
from services.storage_service import StorageError

materials_bp = Blueprint("materials", __name__, url_prefix="/api/materials")


@materials_bp.route("/upload", methods=["POST"])
def upload_material():
    """Upload a PDF/DOCX/TXT file or paste raw text and save with a unique material ID."""
    storage = current_app.extensions["storage_service"]

    try:
        if "file" in request.files and request.files["file"].filename:
            uploaded_file = request.files["file"]
            filename = uploaded_file.filename
            title = (request.form.get("title") or filename).strip()
            file_bytes = uploaded_file.read()
            text = extract_text_from_bytes(filename, file_bytes)
            source_type = filename.rsplit(".", 1)[-1].lower()
        else:
            payload = request.get_json(silent=True) or {}
            raw_text = payload.get("text") or request.form.get("text", "")
            title = (payload.get("title") or request.form.get("title") or "Pasted Study Notes").strip()
            text = validate_extracted_text(raw_text)
            source_type = "text"
    except FileParseError as exc:
        return jsonify({"error": str(exc)}), 400

    material_id = f"mat-{uuid.uuid4().hex[:8]}"
    record = {
        "material_id": material_id,
        "title": title,
        "source_type": source_type,
        "text": text,
        "word_count": len(text.split()),
        "char_count": len(text),
        "preview": text[:240] + ("..." if len(text) > 240 else ""),
    }

    try:
        saved = storage.save_record("materials", material_id, record)
    except StorageError as exc:
        return jsonify({"error": str(exc)}), 500

    return jsonify({"material": saved}), 201


@materials_bp.route("", methods=["GET"])
def list_materials():
    """List all uploaded study materials."""
    storage = current_app.extensions["storage_service"]
    try:
        materials = storage.list_records("materials")
        return jsonify({"materials": materials}), 200
    except StorageError as exc:
        return jsonify({"error": str(exc)}), 500


@materials_bp.route("/<material_id>", methods=["GET"])
def get_material(material_id: str):
    """Retrieve a single study material by ID."""
    storage = current_app.extensions["storage_service"]
    try:
        material = storage.get_record("materials", material_id)
    except StorageError as exc:
        return jsonify({"error": str(exc)}), 500

    if not material:
        return jsonify({"error": f"Material '{material_id}' not found."}), 404
    return jsonify({"material": material}), 200


@materials_bp.route("/<material_id>", methods=["DELETE"])
def delete_material(material_id: str):
    """Delete a study material and its associated generated content."""
    storage = current_app.extensions["storage_service"]
    try:
        deleted = storage.delete_material_cascade(material_id)
    except StorageError as exc:
        return jsonify({"error": str(exc)}), 500

    if not deleted:
        return jsonify({"error": f"Material '{material_id}' not found."}), 404
    return jsonify({"deleted": True, "material_id": material_id}), 200
