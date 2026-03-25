"""
test_organizer.py — Unit tests for File Organizer Pro.

Tests:
  - File scanning
  - Preview mode (dry run)
  - Organization by extension, date, and size
  - Duplicate file handling (safe rename)
  - Undo operation
  - Recursive scanning
  - Invalid directory handling
"""

import os
import sys
import shutil
import tempfile
import unittest

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from organizer import FileOrganizer
from utils import safe_destination, get_category, format_size, get_size_bucket


class TestUtils(unittest.TestCase):
    """Test utility functions."""

    def test_get_category_known(self):
        self.assertEqual(get_category(".jpg"), "Images")
        self.assertEqual(get_category(".PDF"), "Documents")
        self.assertEqual(get_category(".mp4"), "Videos")
        self.assertEqual(get_category(".mp3"), "Audio")
        self.assertEqual(get_category(".zip"), "Archives")
        self.assertEqual(get_category(".py"), "Code")

    def test_get_category_unknown(self):
        self.assertEqual(get_category(".xyz"), "Others")
        self.assertEqual(get_category(".randomext"), "Others")

    def test_format_size(self):
        self.assertIn("B", format_size(500))
        self.assertIn("KB", format_size(2048))
        self.assertIn("MB", format_size(2 * 1024 * 1024))

    def test_get_size_bucket(self):
        self.assertEqual(get_size_bucket(50), "Tiny (<100 KB)")
        self.assertEqual(get_size_bucket(500 * 1024), "Small (100 KB-1 MB)")
        self.assertEqual(get_size_bucket(5 * 1024 * 1024), "Medium (1-10 MB)")
        self.assertEqual(get_size_bucket(20 * 1024 * 1024), "Large (>10 MB)")

    def test_safe_destination_no_conflict(self):
        path = os.path.join(tempfile.gettempdir(), "nonexistent_test_file_abc.txt")
        self.assertEqual(safe_destination(path), path)

    def test_safe_destination_with_conflict(self):
        # Create a temporary file to trigger conflict
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
            original = f.name
        try:
            result = safe_destination(original)
            self.assertNotEqual(result, original)
            self.assertTrue(result.endswith("_1.txt"))
        finally:
            os.unlink(original)


class TestFileOrganizer(unittest.TestCase):
    """Test the FileOrganizer class."""

    def setUp(self):
        """Create a temporary directory with sample files."""
        self.test_dir = tempfile.mkdtemp(prefix="file_organizer_test_")
        self.log_dir = os.path.join(self.test_dir, "_logs")

        # Create sample files
        self.sample_files = [
            "photo.jpg", "document.pdf", "song.mp3", "video.mp4",
            "archive.zip", "script.py", "notes.txt", "image.png",
            "data.csv", "unknown.xyz",
        ]
        for fname in self.sample_files:
            filepath = os.path.join(self.test_dir, fname)
            with open(filepath, "w") as f:
                f.write(f"Sample content for {fname}")

    def tearDown(self):
        """Remove the temporary directory tree."""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_scan_finds_all_files(self):
        org = FileOrganizer(self.test_dir, log_dir=self.log_dir)
        files = org.scan()
        self.assertEqual(len(files), len(self.sample_files))

    def test_preview_returns_moves(self):
        org = FileOrganizer(self.test_dir, log_dir=self.log_dir)
        moves = org.preview(mode="extension")
        self.assertEqual(len(moves), len(self.sample_files))
        # Each move should have required keys
        for m in moves:
            self.assertIn("source", m)
            self.assertIn("destination", m)
            self.assertIn("category", m)

    def test_organize_by_extension(self):
        org = FileOrganizer(self.test_dir, log_dir=self.log_dir)
        summary = org.organize(mode="extension")

        self.assertEqual(summary["moved"], len(self.sample_files))
        self.assertEqual(summary["errors"], 0)

        # Verify category folders were created
        self.assertTrue(os.path.isdir(os.path.join(self.test_dir, "Images")))
        self.assertTrue(os.path.isdir(os.path.join(self.test_dir, "Documents")))
        self.assertTrue(os.path.isdir(os.path.join(self.test_dir, "Audio")))
        self.assertTrue(os.path.isdir(os.path.join(self.test_dir, "Videos")))

        # Verify files are in correct folders
        self.assertTrue(os.path.exists(
            os.path.join(self.test_dir, "Images", "photo.jpg")
        ))
        self.assertTrue(os.path.exists(
            os.path.join(self.test_dir, "Documents", "document.pdf")
        ))

    def test_organize_by_date(self):
        org = FileOrganizer(self.test_dir, log_dir=self.log_dir)
        summary = org.organize(mode="date")
        self.assertEqual(summary["moved"], len(self.sample_files))

    def test_organize_by_size(self):
        org = FileOrganizer(self.test_dir, log_dir=self.log_dir)
        summary = org.organize(mode="size")
        self.assertEqual(summary["moved"], len(self.sample_files))

    def test_undo(self):
        org = FileOrganizer(self.test_dir, log_dir=self.log_dir)
        org.organize(mode="extension")

        # Verify files moved away
        remaining = [f for f in os.listdir(self.test_dir)
                     if os.path.isfile(os.path.join(self.test_dir, f))
                     and not f.startswith(".")]
        self.assertEqual(len(remaining), 0)

        # Undo
        result = org.undo()
        self.assertEqual(result["restored"], len(self.sample_files))
        self.assertEqual(result["errors"], 0)

        # Verify files are back
        restored_files = [f for f in os.listdir(self.test_dir)
                          if os.path.isfile(os.path.join(self.test_dir, f))]
        self.assertEqual(len(restored_files), len(self.sample_files))

    def test_duplicate_handling(self):
        """Test that duplicate files get renamed instead of overwritten."""
        # Create a duplicate
        dup_path = os.path.join(self.test_dir, "photo_copy.jpg")
        with open(dup_path, "w") as f:
            f.write("Duplicate photo content")

        org = FileOrganizer(self.test_dir, log_dir=self.log_dir)
        summary = org.organize(mode="extension")

        # Both JPEGs should exist in Images folder
        images_dir = os.path.join(self.test_dir, "Images")
        jpg_files = [f for f in os.listdir(images_dir) if f.endswith(".jpg")]
        self.assertEqual(len(jpg_files), 2)

    def test_recursive_scan(self):
        """Test recursive directory scanning."""
        # Create a subdirectory with files
        sub_dir = os.path.join(self.test_dir, "subfolder")
        os.makedirs(sub_dir)
        with open(os.path.join(sub_dir, "deep_file.txt"), "w") as f:
            f.write("Nested file")

        org = FileOrganizer(self.test_dir, recursive=True, log_dir=self.log_dir)
        files = org.scan()
        # Should find the original files + the nested one
        self.assertEqual(len(files), len(self.sample_files) + 1)

    def test_invalid_directory(self):
        """Test error handling for an invalid directory."""
        org = FileOrganizer("/nonexistent/path/abc123", log_dir=self.log_dir)
        with self.assertRaises(FileNotFoundError):
            org.scan()

    def test_dry_run(self):
        """Test that dry_run=True doesn't move any files."""
        org = FileOrganizer(self.test_dir, log_dir=self.log_dir)
        summary = org.organize(mode="extension", dry_run=True)
        self.assertEqual(summary["moved"], 0)

        # All original files should still be in place
        remaining = [f for f in os.listdir(self.test_dir)
                     if os.path.isfile(os.path.join(self.test_dir, f))]
        self.assertEqual(len(remaining), len(self.sample_files))


if __name__ == "__main__":
    unittest.main(verbosity=2)
