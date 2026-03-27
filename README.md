# 📁 File Organizer Pro

A full-stack web application that automatically organizes uploaded files into categorized folders with a stunning modern UI.

![Python](https://img.shields.io/badge/Python-3.8+-blue?logo=python)
![Flask](https://img.shields.io/badge/Flask-3.0-green?logo=flask)
![License](https://img.shields.io/badge/License-MIT-yellow)

## ✨ Features

- **Drag & Drop Upload** — Drop files or click to browse, with real-time progress tracking
- **Auto-Categorization** — Files automatically sorted into Images, Videos, Documents, Audio, and Others
- **Duplicate Detection** — MD5 hash-based detection prevents duplicate uploads
- **Clean Naming** — Filenames are automatically sanitized (special chars removed, spaces → underscores)
- **Search & Filter** — Find files by name and filter by category
- **Download & Delete** — Manage organized files directly from the dashboard
- **Modern Glass UI** — Glassmorphism design with animations and responsive layout

## 📂 Project Structure

```
file-organizer-pro/
├── backend/
│   ├── app.py              # Flask REST API server
│   ├── requirements.txt    # Python dependencies
│   ├── uploads/            # Temporary upload storage (auto-created)
│   └── organized/          # Categorized file folders (auto-created)
├── frontend/
│   ├── index.html          # Dashboard page
│   ├── styles.css          # Glassmorphism stylesheet
│   └── app.js              # Frontend application logic
└── README.md
```

## 🚀 Getting Started

### Prerequisites

- **Python 3.8+** installed on your machine

### Installation & Running

```bash
# 1. Navigate to the backend folder
cd file-organizer-pro/backend

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Start the server
python app.py
```

The app will be available at **http://localhost:5050**

### How to Use

1. Open **http://localhost:5000** in your browser
2. **Upload files** by dragging them onto the upload zone or clicking "browse files"
3. Click **"Organize Files"** to auto-sort uploaded files into categories
4. **Search** files using the search bar in the header
5. **Download** or **delete** files using the action buttons that appear on hover

## 🛠️ API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/upload` | Upload one or more files |
| `POST` | `/api/organize` | Organize uploaded files into categories |
| `GET` | `/api/files` | Get all organized & pending files |
| `GET` | `/api/files/<category>/<filename>` | Download a file |
| `DELETE` | `/api/files/<category>/<filename>` | Delete a file |
| `GET` | `/api/search?q=term&category=Images` | Search/filter files |
| `GET` | `/api/stats` | Get dashboard statistics |

## 📁 File Categories

| Category | Extensions |
|----------|-----------|
| Images | `.jpg`, `.jpeg`, `.png`, `.gif`, `.bmp`, `.svg`, `.webp` |
| Videos | `.mp4`, `.mkv`, `.avi`, `.mov`, `.wmv` |
| Documents | `.pdf`, `.docx`, `.doc`, `.txt`, `.xlsx`, `.pptx`, `.csv` |
| Audio | `.mp3`, `.wav`, `.flac`, `.aac`, `.ogg` |
| Others | All remaining file types |

## 📄 License

MIT License — feel free to use, modify, and distribute.
