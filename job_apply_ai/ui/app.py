"""
Flask web application for Job Application AI Agent.

Provides a user-friendly web interface for:
- Uploading CV templates
- Searching for job listings
- Generating tailored CVs
- Downloading results
"""

import os
import logging
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from job_apply_ai.scraper.linkedin import LinkedInScraper
from job_apply_ai.cv_modifier.cv_analyzer import CVAnalyzer, batch_process_jobs
from job_apply_ai.utils.helpers import (
    ensure_directory_exists,
    get_cvs_output_directory,
    get_jobs_output_directory,
)

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {"docx", "doc"}
UPLOAD_FOLDER = "uploads"
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


def create_app():
    """Create and configure the Flask application.

    Returns:
        Configured Flask application instance.
    """
    app = Flask(
        __name__,
        template_folder=Path(__file__).parent / "templates",
        static_folder=Path(__file__).parent / "static",
    )

    # Configure app
    app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE
    app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-key-change-in-production")

    # Create upload folder
    ensure_directory_exists(UPLOAD_FOLDER)

    # Register routes
    @app.route("/")
    def index():
        """Home page."""
        return jsonify({"message": "Job Application AI Agent API", "version": "0.1.0"})

    @app.route("/api/search-jobs", methods=["POST"])
    def search_jobs():
        """Search for job listings."""
        try:
            data = request.get_json()
            keyword = data.get("keyword", "Software Engineer")
            location = data.get("location", "Remote")
            max_jobs = int(data.get("max_jobs", 10))

            logger.info(
                f"Searching for {keyword} jobs in {location}"
            )

            scraper = LinkedInScraper(headless=True)
            jobs = scraper.scrape_job_listings(
                keyword,
                location,
                max_jobs=max_jobs
            )

            if jobs:
                # Save to Excel
                jobs_dir = get_jobs_output_directory()
                from datetime import datetime
                today = datetime.today().strftime("%Y-%m-%d")
                jobs_file = Path(jobs_dir) / f"linkedin_jobs_{today}.xlsx"
                scraper.save_jobs_to_excel(jobs, str(jobs_file))

            return jsonify({
                "success": True,
                "jobs": jobs,
                "count": len(jobs)
            })

        except Exception as e:
            logger.error(f"Error searching jobs: {e}")
            return jsonify({
                "success": False,
                "error": str(e)
            }), 400

    @app.route("/api/upload-cv", methods=["POST"])
    def upload_cv():
        """Upload a CV template."""
        try:
            if "cv" not in request.files:
                return jsonify({"error": "No file provided"}), 400

            file = request.files["cv"]

            if file.filename == "":
                return jsonify({"error": "No file selected"}), 400

            if not allowed_file(file.filename):
                return jsonify({"error": "Invalid file type"}), 400

            filename = secure_filename(file.filename)
            filepath = Path(app.config["UPLOAD_FOLDER"]) / filename
            file.save(str(filepath))

            return jsonify({
                "success": True,
                "filename": filename,
                "path": str(filepath)
            })

        except Exception as e:
            logger.error(f"Error uploading CV: {e}")
            return jsonify({"error": str(e)}), 500

    @app.route("/api/tailor-cv", methods=["POST"])
    def tailor_cv():
        """Tailor a single CV for a job."""
        try:
            data = request.get_json()
            cv_path = data.get("cv_path")
            job_description = data.get("job_description")
            company = data.get("company", "Unknown")
            job_title = data.get("job_title", "Unknown")

            if not cv_path or not job_description:
                return jsonify({"error": "Missing required fields"}), 400

            analyzer = CVAnalyzer()
            output_dir = get_cvs_output_directory()
            output_path = Path(output_dir) / f"CV_{company}_{job_title}.docx"

            # Extract CV content
            cv_content = analyzer.extract_cv_content(cv_path)

            # Tailor CV
            tailored = analyzer.tailor_cv(
                cv_content,
                job_description,
                company,
                job_title
            )

            # Create tailored CV
            cv_file = analyzer.create_tailored_cv(
                cv_path,
                tailored,
                company,
                job_title,
                str(output_path)
            )

            return jsonify({
                "success": True,
                "output_path": str(cv_file),
                "message": "CV tailored successfully"
            })

        except Exception as e:
            logger.error(f"Error tailoring CV: {e}")
            return jsonify({"error": str(e)}), 500

    @app.route("/api/batch-tailor", methods=["POST"])
    def batch_tailor():
        """Tailor multiple CVs in batch."""
        try:
            data = request.get_json()
            jobs_file = data.get("jobs_file")
            cv_path = data.get("cv_path")

            if not jobs_file or not cv_path:
                return jsonify({"error": "Missing required fields"}), 400

            output_dir = get_cvs_output_directory()
            generated_cvs = batch_process_jobs(
                jobs_file,
                cv_path,
                output_dir
            )

            return jsonify({
                "success": True,
                "generated_cvs": generated_cvs,
                "count": len(generated_cvs)
            })

        except Exception as e:
            logger.error(f"Error in batch tailoring: {e}")
            return jsonify({"error": str(e)}), 500

    @app.route("/api/download/<path:filename>", methods=["GET"])
    def download_file(filename):
        """Download a generated file."""
        try:
            filepath = Path(get_cvs_output_directory()) / filename
            if filepath.exists():
                return send_file(str(filepath), as_attachment=True)
            else:
                return jsonify({"error": "File not found"}), 404
        except Exception as e:
            logger.error(f"Error downloading file: {e}")
            return jsonify({"error": str(e)}), 500

    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors."""
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors."""
        logger.error(f"Internal server error: {error}")
        return jsonify({"error": "Internal server error"}), 500

    return app


def allowed_file(filename):
    """Check if file extension is allowed.

    Args:
        filename: Name of the file.

    Returns:
        True if file extension is allowed.
    """
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


if __name__ == "__main__":
    app = create_app()
    app.run(debug=False)
