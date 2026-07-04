"""
Utility functions for the Job Application AI Agent.

Provides helper functions for:
- File and directory operations
- Data validation
- Error handling
"""

import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def ensure_directory_exists(directory_path: str) -> bool:
    """Ensure a directory exists, creating it if necessary.

    Args:
        directory_path: Path to the directory.

    Returns:
        True if directory exists or was created, False otherwise.
    """
    try:
        Path(directory_path).mkdir(parents=True, exist_ok=True)
        logger.debug(f"Directory ensured: {directory_path}")
        return True
    except Exception as e:
        logger.error(f"Error creating directory {directory_path}: {e}")
        return False


def validate_file_path(file_path: str, required_extension: str = None) -> bool:
    """Validate that a file exists and has the correct extension.

    Args:
        file_path: Path to the file.
        required_extension: Required file extension (e.g., '.docx').

    Returns:
        True if file is valid, False otherwise.
    """
    try:
        path = Path(file_path)
        if not path.exists():
            logger.error(f"File does not exist: {file_path}")
            return False

        if required_extension and not str(path).endswith(required_extension):
            logger.error(
                f"File has wrong extension. Expected {required_extension}, "
                f"got {path.suffix}"
            )
            return False

        return True
    except Exception as e:
        logger.error(f"Error validating file {file_path}: {e}")
        return False


def get_output_directory() -> str:
    """Get the output directory for storing results.

    Returns:
        Path to the output directory.
    """
    output_dir = Path.cwd() / "job_apply_ai" / "outputs"
    ensure_directory_exists(str(output_dir))
    return str(output_dir)


def get_jobs_output_directory() -> str:
    """Get the directory for storing job listings.

    Returns:
        Path to the jobs output directory.
    """
    jobs_dir = Path.cwd() / "job_apply_ai" / "outputs" / "jobs"
    ensure_directory_exists(str(jobs_dir))
    return str(jobs_dir)


def get_cvs_output_directory() -> str:
    """Get the directory for storing generated CVs.

    Returns:
        Path to the CVs output directory.
    """
    cvs_dir = Path.cwd() / "job_apply_ai" / "outputs" / "cvs"
    ensure_directory_exists(str(cvs_dir))
    return str(cvs_dir)
