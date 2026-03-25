"""
utils.py — Utility functions for File Organizer Pro.

Provides:
  - Logging configuration
  - Extension-to-category mapping
  - Safe filename generation (duplicate handling)
  - Human-readable file size formatting
"""

import os
import logging
from datetime import datetime

# ─────────────────────────────────────────────
# Extension → Category mapping
# ─────────────────────────────────────────────

CATEGORY_MAP = {
    # Images
    ".jpg": "Images", ".jpeg": "Images", ".png": "Images",
    ".gif": "Images", ".bmp": "Images", ".svg": "Images",
    ".webp": "Images", ".ico": "Images", ".tiff": "Images",

    # Documents
    ".pdf": "Documents", ".docx": "Documents", ".doc": "Documents",
    ".txt": "Documents", ".xlsx": "Documents", ".xls": "Documents",
    ".pptx": "Documents", ".ppt": "Documents", ".odt": "Documents",
    ".ods": "Documents", ".csv": "Documents", ".rtf": "Documents",

    # Videos
    ".mp4": "Videos", ".mkv": "Videos", ".avi": "Videos",
    ".mov": "Videos", ".wmv": "Videos", ".flv": "Videos",
    ".webm": "Videos",

    # Audio
    ".mp3": "Audio", ".wav": "Audio", ".flac": "Audio",
    ".aac": "Audio", ".ogg": "Audio", ".wma": "Audio",
    ".m4a": "Audio",

    # Archives
    ".zip": "Archives", ".rar": "Archives", ".7z": "Archives",
    ".tar": "Archives", ".gz": "Archives", ".bz2": "Archives",
    ".xz": "Archives",

    # Code
    ".py": "Code", ".js": "Code", ".ts": "Code",
    ".html": "Code", ".css": "Code", ".java": "Code",
    ".c": "Code", ".cpp": "Code", ".h": "Code",
    ".rb": "Code", ".go": "Code", ".rs": "Code",
    ".php": "Code", ".swift": "Code", ".kt": "Code",
    ".json": "Code", ".xml": "Code", ".yaml": "Code",
    ".yml": "Code", ".sh": "Code", ".bat": "Code",
    ".sql": "Code", ".md": "Code",

    # Executables / Installers
    ".exe": "Executables", ".msi": "Executables", ".dmg": "Executables",
    ".deb": "Executables", ".rpm": "Executables", ".app": "Executables",
}

# Size-based buckets (in bytes)
SIZE_BUCKETS = [
    (10 * 1024 * 1024,       "Large (>10 MB)"),
    (1 * 1024 * 1024,        "Medium (1-10 MB)"),
    (100 * 1024,             "Small (100 KB-1 MB)"),
    (0,                      "Tiny (<100 KB)"),
]


def setup_logging(log_dir: str = "logs") -> logging.Logger:
    """
    Configure and return a logger that writes to both a file and stdout.

    Args:
        log_dir: Directory to store the log file.

    Returns:
        Configured Logger instance.
    """
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, "organizer.log")

    logger = logging.getLogger("FileOrganizerPro")
    # Avoid adding duplicate handlers if called multiple times
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)-8s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # File handler
    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    return logger


def get_category(extension: str) -> str:
    """Return the category name for a given file extension."""
    return CATEGORY_MAP.get(extension.lower(), "Others")


def get_size_bucket(size_bytes: int) -> str:
    """Return a human-readable size-bucket label for the given size in bytes."""
    for threshold, label in SIZE_BUCKETS:
        if size_bytes >= threshold:
            return label
    return "Tiny (<100 KB)"


def get_date_folder(timestamp: float) -> str:
    """Return a folder name based on the file's modification date (YYYY-MM)."""
    dt = datetime.fromtimestamp(timestamp)
    return dt.strftime("%Y-%m")


def safe_destination(dest_path: str) -> str:
    """
    Generate a safe file path that avoids overwriting existing files.

    If /path/to/file.txt exists, returns /path/to/file_1.txt, file_2.txt, etc.

    Args:
        dest_path: The desired destination path.

    Returns:
        A path guaranteed not to collide with an existing file.
    """
    if not os.path.exists(dest_path):
        return dest_path

    base, ext = os.path.splitext(dest_path)
    counter = 1
    while True:
        new_path = f"{base}_{counter}{ext}"
        if not os.path.exists(new_path):
            return new_path
        counter += 1


def format_size(size_bytes: int) -> str:
    """Return a human-readable string for a size in bytes."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size_bytes) < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"
