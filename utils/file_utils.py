"""
File Upload Utilities
Secure PDF upload handling with path traversal prevention.
"""

import os
import re
import logging
from werkzeug.utils import secure_filename

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {"pdf"}
MAX_FILE_SIZE_MB = 5
UPLOAD_FOLDER = os.path.join("static", "resumes")


def allowed_file(filename: str) -> bool:
    """Check if file has an allowed extension."""
    return (
        "." in filename and
        filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def is_valid_pdf_bytes(file_bytes: bytes) -> bool:
    """Check PDF magic bytes to verify it's actually a PDF."""
    return file_bytes[:4] == b'%PDF'


def safe_candidate_filename(name: str) -> str:
    """
    Generate a safe filename from a candidate name.
    Prevents path traversal and special character attacks.
    """
    # Remove anything that's not alphanumeric, space, underscore, or hyphen
    clean_name = re.sub(r'[^\w\s\-]', '', name)
    clean_name = clean_name.strip().replace(' ', '_')
    # Use werkzeug's secure_filename as a second pass
    return secure_filename(f"{clean_name}.pdf")


def save_resume(file_storage, candidate_name: str) -> tuple[bool, str, str]:
    """
    Securely save an uploaded resume PDF.

    Returns:
        (success: bool, filepath: str, error_message: str)
    """
    # ── Validate file object ──
    if not file_storage or file_storage.filename == "":
        return False, "", "No file selected."

    if not allowed_file(file_storage.filename):
        return False, "", "Only PDF files are allowed."

    # ── Check file size (read first 5MB + 1 byte to detect oversize) ──
    file_bytes = file_storage.read(MAX_FILE_SIZE_MB * 1024 * 1024 + 1)
    if len(file_bytes) > MAX_FILE_SIZE_MB * 1024 * 1024:
        return False, "", f"File size exceeds {MAX_FILE_SIZE_MB}MB limit."

    # ── Validate PDF magic bytes ──
    if not is_valid_pdf_bytes(file_bytes):
        return False, "", "Uploaded file is not a valid PDF."

    # ── Ensure upload directory exists ──
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    # ── Build safe path ──
    filename = safe_candidate_filename(candidate_name)
    filepath = os.path.join(UPLOAD_FOLDER, filename)

    # ── Prevent path traversal: ensure resolved path is inside upload folder ──
    abs_upload = os.path.abspath(UPLOAD_FOLDER)
    abs_filepath = os.path.abspath(filepath)
    if not abs_filepath.startswith(abs_upload):
        logger.error(f"[Upload] Path traversal attempt detected: {filepath}")
        return False, "", "Invalid file path."

    # ── Write the file ──
    try:
        with open(filepath, "wb") as f:
            f.write(file_bytes)
        logger.info(f"[Upload] Resume saved: {filepath}")
        return True, filename, ""
    except OSError as e:
        logger.error(f"[Upload] Failed to save file: {e}")
        return False, "", "Failed to save file. Please try again."


def extract_resume_text(filepath: str) -> tuple[bool, str]:
    """
    Extract text from a PDF resume.

    Returns:
        (success: bool, text: str)
    """
    try:
        from pypdf import PdfReader
        reader = PdfReader(filepath)
        text = ""
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"

        if not text.strip():
            logger.warning(f"[PDF] No text extracted from {filepath} (possibly scanned PDF)")
            return True, ""  # Return success with empty text rather than failing

        return True, text

    except Exception as e:
        logger.error(f"[PDF] Failed to extract text from {filepath}: {e}")
        return False, ""
