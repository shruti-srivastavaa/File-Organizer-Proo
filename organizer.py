"""
organizer.py — Core logic for File Organizer Pro.

Provides the FileOrganizer class that handles:
  - Directory scanning (flat or recursive)
  - File categorization (by extension, date, or size)
  - Moving files into categorized subfolders
  - Preview (dry-run) mode
  - Undo last operation
  - Full action logging
"""

import os
import json
import shutil
from typing import List, Dict, Optional

from utils import (
    setup_logging,
    get_category,
    get_size_bucket,
    get_date_folder,
    safe_destination,
    format_size,
)

# Path to persist undo history between sessions
UNDO_HISTORY_FILE = ".organizer_undo.json"


class FileOrganizer:
    """
    Scans a directory and organizes files into categorized subfolders.

    Attributes:
        directory: The root directory to organize.
        recursive: Whether to scan subdirectories.
        logger: Logger instance for action logging.
        _move_history: Stack of (source, destination) tuples for undo support.
    """

    def __init__(self, directory: str, recursive: bool = False, log_dir: str = "logs"):
        """
        Initialize the FileOrganizer.

        Args:
            directory: Absolute or relative path to the target directory.
            recursive: If True, scan subdirectories as well.
            log_dir: Directory where log files are stored.
        """
        self.directory = os.path.abspath(directory)
        self.recursive = recursive
        self.logger = setup_logging(log_dir)
        self._move_history: List[Dict[str, str]] = []
        self._stats = {"moved": 0, "skipped": 0, "errors": 0}

    # ─────────────────────────────────────────────
    # Scanning
    # ─────────────────────────────────────────────

    def scan(self) -> List[Dict]:
        """
        Scan the target directory and return metadata for each file found.

        Returns:
            List of dicts with keys: path, name, extension, size, modified.
        """
        self.logger.info(f"Scanning directory: {self.directory} (recursive={self.recursive})")

        if not os.path.isdir(self.directory):
            self.logger.error(f"Invalid directory: {self.directory}")
            raise FileNotFoundError(f"Directory not found: {self.directory}")

        files = []
        if self.recursive:
            for root, dirs, filenames in os.walk(self.directory):
                # Skip already-organized category folders at root level
                if root == self.directory:
                    dirs[:] = [d for d in dirs if not self._is_category_folder(d)]
                for fname in filenames:
                    info = self._file_info(os.path.join(root, fname))
                    if info:
                        files.append(info)
        else:
            for entry in os.scandir(self.directory):
                if entry.is_file():
                    info = self._file_info(entry.path)
                    if info:
                        files.append(info)

        self.logger.info(f"Found {len(files)} file(s)")
        return files

    # ─────────────────────────────────────────────
    # Preview (dry run)
    # ─────────────────────────────────────────────

    def preview(self, mode: str = "extension") -> List[Dict[str, str]]:
        """
        Show what would happen without moving any files.

        Args:
            mode: 'extension', 'date', or 'size'.

        Returns:
            List of dicts with keys: source, destination, category.
        """
        return self._plan_moves(mode)

    # ─────────────────────────────────────────────
    # Organize (execute)
    # ─────────────────────────────────────────────

    def organize(self, mode: str = "extension", dry_run: bool = False,
                 progress_callback=None) -> Dict:
        """
        Organize files in the target directory.

        Args:
            mode: 'extension', 'date', or 'size'.
            dry_run: If True, only preview without moving.
            progress_callback: Optional callable(current, total) for GUI progress.

        Returns:
            Summary dict with keys: moved, skipped, errors, details.
        """
        self._stats = {"moved": 0, "skipped": 0, "errors": 0}
        self._move_history.clear()

        planned = self._plan_moves(mode)
        total = len(planned)

        if dry_run:
            self.logger.info("Dry-run mode — no files were moved.")
            return {"moved": 0, "skipped": 0, "errors": 0, "details": planned}

        self.logger.info(f"Organizing {total} file(s) by {mode}...")

        for idx, move in enumerate(planned):
            try:
                src = move["source"]
                dest_dir = os.path.dirname(move["destination"])
                os.makedirs(dest_dir, exist_ok=True)

                final_dest = safe_destination(move["destination"])
                shutil.move(src, final_dest)

                self._move_history.append({"source": src, "destination": final_dest})
                self._stats["moved"] += 1
                self.logger.info(f"Moved: {os.path.basename(src)} → {move['category']}/")

            except PermissionError:
                self._stats["errors"] += 1
                self.logger.error(f"Permission denied: {move['source']}")
            except Exception as e:
                self._stats["errors"] += 1
                self.logger.error(f"Error moving {move['source']}: {e}")

            if progress_callback:
                progress_callback(idx + 1, total)

        # Save undo history to disk
        self._save_undo_history()

        summary = {**self._stats, "details": planned}
        self.logger.info(
            f"Done — Moved: {self._stats['moved']}, "
            f"Skipped: {self._stats['skipped']}, "
            f"Errors: {self._stats['errors']}"
        )
        return summary

    # ─────────────────────────────────────────────
    # Undo
    # ─────────────────────────────────────────────

    def undo(self, progress_callback=None) -> Dict:
        """
        Undo the last organize operation by moving files back to their original locations.

        Returns:
            Summary dict with keys: restored, errors.
        """
        history = self._load_undo_history()
        if not history:
            self.logger.warning("Nothing to undo.")
            return {"restored": 0, "errors": 0}

        restored = 0
        errors = 0
        total = len(history)

        self.logger.info(f"Undoing last operation ({total} file(s))...")

        for idx, record in enumerate(reversed(history)):
            try:
                if os.path.exists(record["destination"]):
                    # Ensure original directory exists
                    os.makedirs(os.path.dirname(record["source"]), exist_ok=True)
                    shutil.move(record["destination"], record["source"])
                    restored += 1
                    self.logger.info(
                        f"Restored: {os.path.basename(record['source'])}"
                    )
                else:
                    self.logger.warning(
                        f"File not found (may have been moved manually): "
                        f"{record['destination']}"
                    )
                    errors += 1
            except Exception as e:
                errors += 1
                self.logger.error(f"Undo error: {e}")

            if progress_callback:
                progress_callback(idx + 1, total)

        # Clean up empty category folders
        self._cleanup_empty_dirs()

        # Clear undo history
        self._clear_undo_history()

        self.logger.info(f"Undo complete — Restored: {restored}, Errors: {errors}")
        return {"restored": restored, "errors": errors}

    # ─────────────────────────────────────────────
    # Private helpers
    # ─────────────────────────────────────────────

    def _file_info(self, filepath: str) -> Optional[Dict]:
        """Gather metadata for a single file."""
        try:
            stat = os.stat(filepath)
            _, ext = os.path.splitext(filepath)
            return {
                "path": filepath,
                "name": os.path.basename(filepath),
                "extension": ext.lower(),
                "size": stat.st_size,
                "modified": stat.st_mtime,
            }
        except (PermissionError, OSError) as e:
            self.logger.warning(f"Cannot access {filepath}: {e}")
            return None

    def _plan_moves(self, mode: str) -> List[Dict[str, str]]:
        """Build a list of planned moves based on the organization mode."""
        files = self.scan()
        moves = []

        for f in files:
            if mode == "extension":
                category = get_category(f["extension"])
            elif mode == "date":
                category = get_date_folder(f["modified"])
            elif mode == "size":
                category = get_size_bucket(f["size"])
            else:
                category = get_category(f["extension"])

            dest_dir = os.path.join(self.directory, category)
            dest_path = os.path.join(dest_dir, f["name"])

            moves.append({
                "source": f["path"],
                "destination": dest_path,
                "category": category,
                "size": format_size(f["size"]),
            })

        return moves

    def _is_category_folder(self, dirname: str) -> bool:
        """Check whether a folder name matches one of or known category names."""
        known = {
            "Images", "Documents", "Videos", "Audio", "Archives",
            "Code", "Executables", "Others",
            # Size buckets
            "Large (>10 MB)", "Medium (1-10 MB)",
            "Small (100 KB-1 MB)", "Tiny (<100 KB)",
        }
        # Also skip date-format folders like 2024-01
        if len(dirname) == 7 and dirname[4] == "-":
            return True
        return dirname in known

    def _save_undo_history(self):
        """Persist the move history to a JSON file in the target directory."""
        path = os.path.join(self.directory, UNDO_HISTORY_FILE)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self._move_history, f, indent=2)
        except Exception as e:
            self.logger.error(f"Could not save undo history: {e}")

    def _load_undo_history(self) -> List[Dict[str, str]]:
        """Load the move history from disk."""
        path = os.path.join(self.directory, UNDO_HISTORY_FILE)
        if not os.path.exists(path):
            return []
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"Could not load undo history: {e}")
            return []

    def _clear_undo_history(self):
        """Remove the undo history file."""
        path = os.path.join(self.directory, UNDO_HISTORY_FILE)
        if os.path.exists(path):
            os.remove(path)

    def _cleanup_empty_dirs(self):
        """Remove empty category subdirectories after undo."""
        try:
            for entry in os.scandir(self.directory):
                if entry.is_dir() and not os.listdir(entry.path):
                    os.rmdir(entry.path)
                    self.logger.info(f"Removed empty folder: {entry.name}/")
        except Exception as e:
            self.logger.warning(f"Cleanup error: {e}")
