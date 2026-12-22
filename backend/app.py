"""StudyAI Flask REST API entry point."""

from pathlib import Path
from typing import Optional
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from config import Config
from routes.analytics import analytics_bp
from routes.materials import materials_bp
from routes.study_tools import study_tools_bp
from services.ai_service import AIService
from services.storage_service import StorageService


def create_app(
    storage_service: Optional[StorageService] = None,
    ai_service: Optional[AIService] = None,
) -> Flask:
    """Create and configure the Flask application."""
    dist_dir = Path(__file__).resolve().parent.parent / "frontend" / "dist"
    app = Flask(__name__, static_folder=str(dist_dir), static_url_path="")
    app.config.from_object(Config)

    Config.LOCAL_DATA_DIR.mkdir(parents=True, exist_ok=True)
    CORS(app, resources={r"/api/*": {"origins": Config.CORS_ORIGINS}})

    app.extensions["storage_service"] = storage_service or StorageService()
    app.extensions["ai_service"] = ai_service or AIService()

    app.register_blueprint(materials_bp)
    app.register_blueprint(study_tools_bp)
    app.register_blueprint(analytics_bp)

    @app.route("/api/health", methods=["GET"])
    def health_check():
        """Verify the backend server and active storage/AI configuration."""
        storage = app.extensions["storage_service"]
        return jsonify(
            {
                "status": "ok",
                "service": "StudyAI API",
                "model": Config.GROQ_MODEL,
                "groq_configured": bool(Config.GROQ_API_KEY)
                and Config.GROQ_API_KEY != "your_groq_api_key_here",
                "storage_mode": storage.backend_mode,
            }
        ), 200

    @app.errorhandler(413)
    def file_too_large(_err):
        return jsonify({"error": "Uploaded file exceeds maximum allowed size."}), 413

    @app.errorhandler(404)
    def not_found(_err):
        return jsonify({"error": "Endpoint not found."}), 404

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_frontend(path: str):
        """Serve the built React SPA when frontend/dist exists."""
        if path.startswith("api/"):
            return jsonify({"error": "Endpoint not found."}), 404
        if dist_dir.exists():
            target = dist_dir / path
            if path and target.is_file():
                return send_from_directory(dist_dir, path)
            return send_from_directory(dist_dir, "index.html")
        return jsonify({"message": "StudyAI API is running. Start Vite dev server or build frontend/dist."}), 200

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(
        host="0.0.0.0",
        port=Config.PORT,
        debug=(Config.FLASK_ENV == "development"),
    )
