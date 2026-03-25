# 📁 File Organizer Pro

A powerful Python desktop application that automatically organizes files into categorized folders based on file type, modification date, or size — with a beautiful dark-mode GUI, full CLI support, undo capability, and smart duplicate handling.

---

## ✨ Features

### Core
- **Smart categorization** — Automatically sorts files into folders: Images, Documents, Videos, Audio, Archives, Code, Executables, Others
- **Multiple modes** — Organize by file extension, modification date, or file size
- **Duplicate handling** — Intelligently renames files (`file_1.txt`, `file_2.txt`) to avoid overwrites
- **Recursive scanning** — Optionally include subdirectories
- **Preview mode** — See exactly what will change before committing
- **Undo support** — Reverse the last operation and restore all files

### GUI (Tkinter)
- 🌑 **Dark mode** theme with modern aesthetics
- 📂 Folder selection button + drag-and-drop support (via `tkinterdnd2`)
- ✨ Organize / 👁 Preview / ↩ Undo buttons
- 📊 Real-time progress bar
- 📋 Scrollable output log
- ⏱ **Auto-scheduling** — Run organization every N minutes

### CLI
- Full `argparse`-based interface
- Formatted terminal output with progress bar
- All features accessible via command-line flags

### Logging
- All actions logged to `logs/organizer.log` with timestamps
- Console + file output

---

## 📦 Installation

### Prerequisites
- **Python 3.8+** (uses only standard library modules)

### Setup

```bash
# Clone or download the project
cd file-organizer-pro

# (Optional) Create a virtual environment
python -m venv venv
source venv/bin/activate   # macOS/Linux
# venv\Scripts\activate    # Windows

# (Optional) Install drag-and-drop support
pip install tkinterdnd2
```

No other dependencies needed — the project uses only Python's standard library.

---

## 🚀 Usage

### GUI Mode

```bash
python main.py
```

1. Click **Browse…** or drag-and-drop a folder
2. Select organize mode: **Extension** / **Date** / **Size**
3. Toggle **Recursive** if needed
4. Click **👁 Preview** to see planned changes
5. Click **✨ Organize** to execute
6. Click **↩ Undo** to reverse

### CLI Mode

```bash
# Organize by file extension (default)
python cli.py --dir ~/Downloads

# Organize by modification date
python cli.py --dir ~/Downloads --mode date

# Organize by file size
python cli.py --dir ~/Downloads --mode size

# Preview changes without moving files
python cli.py --dir ~/Downloads --preview

# Scan subdirectories recursively
python cli.py --dir ~/Downloads --recursive

# Undo the last operation
python cli.py --dir ~/Downloads --undo
```

---

## 📂 Project Structure

```
file-organizer-pro/
├── main.py              # Tkinter GUI entry point
├── cli.py               # CLI entry point
├── organizer.py         # Core logic (scan, categorize, move, undo)
├── utils.py             # Utilities (logging, categories, safe naming)
├── test_organizer.py    # Unit tests
├── requirements.txt     # Dependencies
├── README.md            # This file
├── logs/                # Auto-generated log directory
│   └── organizer.log
└── sample/              # Sample directory for testing
    ├── report.pdf
    ├── photo.jpg
    ├── song.mp3
    ├── video.mp4
    ├── data.csv
    └── notes.txt
```

---

## 🧪 Running Tests

```bash
# Using unittest
python -m unittest test_organizer -v

# Using pytest (if installed)
python -m pytest test_organizer.py -v
```

Tests cover:
- File scanning (flat + recursive)
- Preview / dry-run mode
- Organization by all three modes
- Duplicate file handling
- Undo operation
- Invalid directory error handling

---

## 📸 GUI Screenshots

The GUI features a modern dark-mode interface with:
- Folder selection field with browse button
- Radio buttons for organize mode selection
- Progress bar for real-time feedback
- Scrollable output area showing file operations
- Auto-scheduler controls

---

## 🗂️ Category Mapping

| Category     | Extensions                                           |
|-------------|------------------------------------------------------|
| Images      | jpg, jpeg, png, gif, bmp, svg, webp, ico, tiff       |
| Documents   | pdf, docx, doc, txt, xlsx, xls, pptx, csv, rtf       |
| Videos      | mp4, mkv, avi, mov, wmv, flv, webm                   |
| Audio       | mp3, wav, flac, aac, ogg, wma, m4a                   |
| Archives    | zip, rar, 7z, tar, gz, bz2, xz                       |
| Code        | py, js, ts, html, css, java, c, cpp, json, yaml, sh  |
| Executables | exe, msi, dmg, deb, rpm, app                          |
| Others      | Everything else                                       |

---

## 📝 License

This project is open-source and available under the MIT License.
