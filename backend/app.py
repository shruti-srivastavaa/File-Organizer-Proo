"""
File Organizer Pro - Backend Application
Flask REST API for uploading, organizing, and managing files by category.
"""

import os
import hashlib
import re
import json
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename

# ─── Configuration ───────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
ORGANIZED_FOLDER = os.path.join(BASE_DIR, 'organized')
FRONTEND_FOLDER = os.path.join(BASE_DIR, '..', 'frontend')

# Maximum upload size: 50 MB
MAX_CONTENT_LENGTH = 50 * 1024 * 1024

# Category → extension mapping
CATEGORIES = {
    'Images': {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp', '.ico', '.tiff'},
    'Videos': {'.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv', '.webm'},
    'Documents': {'.pdf', '.docx', '.doc', '.txt', '.xlsx', '.xls', '.pptx', '.ppt', '.csv', '.rtf', '.odt'},
    'Audio': {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a'},
}

# ─── App Setup ───────────────────────────────────────────────────────────────

app = Flask(__name__, static_folder=FRONTEND_FOLDER, static_url_path='')
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
CORS(app)

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(ORGANIZED_FOLDER, exist_ok=True)


# ─── Utility Functions ──────────────────────────────────────────────────────

def get_file_hash(filepath):
    """Compute MD5 hash of a file for duplicate detection."""
    hasher = hashlib.md5()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


def clean_filename(filename):
    """Clean a filename: remove special chars, replace spaces with underscores."""
    name, ext = os.path.splitext(filename)
    # Remove non-alphanumeric chars (keep underscores, hyphens)
    name = re.sub(r'[^\w\-]', '_', name)
    # Collapse multiple underscores
    name = re.sub(r'_+', '_', name).strip('_')
    # Lowercase extension
    return f"{name}{ext.lower()}"


def get_category(filename):
    """Determine the category for a file based on its extension."""
    ext = os.path.splitext(filename)[1].lower()
    for category, extensions in CATEGORIES.items():
        if ext in extensions:
            return category
    return 'Others'


def get_unique_path(directory, filename):
    """Generate a unique file path by appending a counter if the file already exists."""
    filepath = os.path.join(directory, filename)
    if not os.path.exists(filepath):
        return filepath
    name, ext = os.path.splitext(filename)
    counter = 1
    while os.path.exists(os.path.join(directory, f"{name}_{counter}{ext}")):
        counter += 1
    return os.path.join(directory, f"{name}_{counter}{ext}")


def get_all_hashes(directory):
    """Get MD5 hashes of all files in a directory tree."""
    hashes = {}
    for root, _, files in os.walk(directory):
        for f in files:
            path = os.path.join(root, f)
            try:
                h = get_file_hash(path)
                hashes[h] = path
            except (IOError, OSError):
                pass
    return hashes


def format_size(size_bytes):
    """Format file size to human-readable string."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"


# ─── Routes: Frontend Serving ───────────────────────────────────────────────

@app.route('/')
def serve_frontend():
    """Serve the main frontend page."""
    return send_from_directory(FRONTEND_FOLDER, 'index.html')


@app.route('/<path:path>')
def serve_static(path):
    """Serve frontend static assets."""
    return send_from_directory(FRONTEND_FOLDER, path)


# ─── Routes: API ────────────────────────────────────────────────────────────

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """
    Upload one or more files.
    - Cleans filenames
    - Detects duplicates via MD5 hash
    - Auto-organizes into category folders immediately
    - Returns upload result with file details
    """
    if 'files' not in request.files:
        return jsonify({'error': 'No files provided'}), 400

    files = request.files.getlist('files')
    if not files or all(f.filename == '' for f in files):
        return jsonify({'error': 'No files selected'}), 400

    # Get existing hashes for duplicate detection
    existing_hashes = get_all_hashes(UPLOAD_FOLDER)
    existing_hashes.update(get_all_hashes(ORGANIZED_FOLDER))

    results = []
    duplicates = []

    for file in files:
        if file.filename == '':
            continue

        # Clean and secure the filename
        original_name = file.filename
        cleaned_name = clean_filename(secure_filename(original_name))

        # Save to a temp path first to compute hash
        temp_path = os.path.join(UPLOAD_FOLDER, f".tmp_{cleaned_name}")
        file.save(temp_path)

        # Check for duplicates
        file_hash = get_file_hash(temp_path)
        if file_hash in existing_hashes:
            os.remove(temp_path)
            duplicates.append({
                'filename': original_name,
                'duplicate_of': os.path.basename(existing_hashes[file_hash])
            })
            continue

        # Auto-organize: move directly into the correct category folder
        category = get_category(cleaned_name)
        category_dir = os.path.join(ORGANIZED_FOLDER, category)
        os.makedirs(category_dir, exist_ok=True)

        final_path = get_unique_path(category_dir, cleaned_name)
        os.rename(temp_path, final_path)
        existing_hashes[file_hash] = final_path

        file_size = os.path.getsize(final_path)

        results.append({
            'original_name': original_name,
            'saved_name': os.path.basename(final_path),
            'size': format_size(file_size),
            'size_bytes': file_size,
            'category': category,
            'uploaded_at': datetime.now().isoformat()
        })

    response = {
        'success': True,
        'uploaded': results,
        'duplicates': duplicates,
        'message': f"{len(results)} file(s) uploaded & organized successfully."
    }

    if duplicates:
        response['message'] += f" {len(duplicates)} duplicate(s) skipped."

    return jsonify(response), 200


@app.route('/api/organize', methods=['POST'])
def organize_files():
    """
    Organize all files in the uploads folder into categorized subfolders
    inside the organized folder.
    """
    files_in_upload = os.listdir(UPLOAD_FOLDER)
    # Filter out temp / hidden files
    files_in_upload = [f for f in files_in_upload if not f.startswith('.')]

    if not files_in_upload:
        return jsonify({
            'success': True,
            'message': 'No files to organize.',
            'organized': {}
        }), 200

    organized = {}
    moved_count = 0

    for filename in files_in_upload:
        src_path = os.path.join(UPLOAD_FOLDER, filename)
        if not os.path.isfile(src_path):
            continue

        category = get_category(filename)
        category_dir = os.path.join(ORGANIZED_FOLDER, category)
        os.makedirs(category_dir, exist_ok=True)

        # Check for duplicates in the organized folder
        file_hash = get_file_hash(src_path)
        organized_hashes = get_all_hashes(ORGANIZED_FOLDER)

        if file_hash in organized_hashes:
            # Duplicate found in organized folder — remove from uploads
            os.remove(src_path)
            continue

        dest_path = get_unique_path(category_dir, filename)
        os.rename(src_path, dest_path)
        moved_count += 1

        if category not in organized:
            organized[category] = []
        organized[category].append({
            'filename': os.path.basename(dest_path),
            'size': format_size(os.path.getsize(dest_path))
        })

    return jsonify({
        'success': True,
        'message': f"{moved_count} file(s) organized into categories.",
        'organized': organized
    }), 200


@app.route('/api/files', methods=['GET'])
def get_files():
    """
    Return all organized files grouped by category,
    plus any pending (unorganized) files.
    """
    categories = {}

    # Organized files
    if os.path.exists(ORGANIZED_FOLDER):
        for category_name in sorted(os.listdir(ORGANIZED_FOLDER)):
            category_path = os.path.join(ORGANIZED_FOLDER, category_name)
            if not os.path.isdir(category_path):
                continue

            files = []
            for filename in sorted(os.listdir(category_path)):
                filepath = os.path.join(category_path, filename)
                if os.path.isfile(filepath):
                    files.append({
                        'filename': filename,
                        'size': format_size(os.path.getsize(filepath)),
                        'size_bytes': os.path.getsize(filepath),
                        'category': category_name,
                        'modified': datetime.fromtimestamp(
                            os.path.getmtime(filepath)
                        ).isoformat()
                    })
            if files:
                categories[category_name] = files

    # Pending (unorganized) files
    pending = []
    if os.path.exists(UPLOAD_FOLDER):
        for filename in sorted(os.listdir(UPLOAD_FOLDER)):
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            if os.path.isfile(filepath) and not filename.startswith('.'):
                pending.append({
                    'filename': filename,
                    'size': format_size(os.path.getsize(filepath)),
                    'size_bytes': os.path.getsize(filepath),
                    'category': get_category(filename),
                    'modified': datetime.fromtimestamp(
                        os.path.getmtime(filepath)
                    ).isoformat()
                })

    return jsonify({
        'success': True,
        'categories': categories,
        'pending': pending
    }), 200


@app.route('/api/files/<category>/<filename>', methods=['GET'])
def download_file(category, filename):
    """Download a specific organized file (as attachment)."""
    category_path = os.path.join(ORGANIZED_FOLDER, category)
    filepath = os.path.join(category_path, filename)

    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404

    return send_file(filepath, as_attachment=True)


@app.route('/api/open/<category>/<filename>', methods=['GET'])
def open_file(category, filename):
    """Open/preview a file in the browser (served inline, not as download)."""
    category_path = os.path.join(ORGANIZED_FOLDER, category)
    filepath = os.path.join(category_path, filename)

    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404

    return send_file(filepath, as_attachment=False)


@app.route('/api/files/<category>/<filename>', methods=['DELETE'])
def delete_file(category, filename):
    """Delete a specific organized file."""
    filepath = os.path.join(ORGANIZED_FOLDER, category, filename)

    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404

    os.remove(filepath)

    # Remove empty category folder
    category_path = os.path.join(ORGANIZED_FOLDER, category)
    if os.path.isdir(category_path) and not os.listdir(category_path):
        os.rmdir(category_path)

    return jsonify({
        'success': True,
        'message': f"'{filename}' deleted successfully."
    }), 200


@app.route('/api/search', methods=['GET'])
def search_files():
    """
    Search and filter organized files.
    Query params:
        q        — search term (matches filename)
        category — filter by category name
    """
    query = request.args.get('q', '').lower().strip()
    category_filter = request.args.get('category', '').strip()

    results = []

    if os.path.exists(ORGANIZED_FOLDER):
        for category_name in os.listdir(ORGANIZED_FOLDER):
            category_path = os.path.join(ORGANIZED_FOLDER, category_name)
            if not os.path.isdir(category_path):
                continue

            # Apply category filter
            if category_filter and category_name.lower() != category_filter.lower():
                continue

            for filename in os.listdir(category_path):
                filepath = os.path.join(category_path, filename)
                if not os.path.isfile(filepath):
                    continue

                # Apply search query
                if query and query not in filename.lower():
                    continue

                results.append({
                    'filename': filename,
                    'category': category_name,
                    'size': format_size(os.path.getsize(filepath)),
                    'size_bytes': os.path.getsize(filepath),
                    'modified': datetime.fromtimestamp(
                        os.path.getmtime(filepath)
                    ).isoformat()
                })

    return jsonify({
        'success': True,
        'results': results,
        'count': len(results)
    }), 200


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Return dashboard statistics."""
    stats = {
        'total_files': 0,
        'total_size': 0,
        'pending_files': 0,
        'categories': {}
    }

    # Count organized files
    if os.path.exists(ORGANIZED_FOLDER):
        for category_name in os.listdir(ORGANIZED_FOLDER):
            category_path = os.path.join(ORGANIZED_FOLDER, category_name)
            if not os.path.isdir(category_path):
                continue
            count = 0
            size = 0
            for filename in os.listdir(category_path):
                filepath = os.path.join(category_path, filename)
                if os.path.isfile(filepath):
                    count += 1
                    size += os.path.getsize(filepath)
            if count > 0:
                stats['categories'][category_name] = {
                    'count': count,
                    'size': format_size(size),
                    'size_bytes': size
                }
                stats['total_files'] += count
                stats['total_size'] += size

    # Count pending files
    if os.path.exists(UPLOAD_FOLDER):
        for filename in os.listdir(UPLOAD_FOLDER):
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            if os.path.isfile(filepath) and not filename.startswith('.'):
                stats['pending_files'] += 1
                stats['total_size'] += os.path.getsize(filepath)

    stats['total_size_formatted'] = format_size(stats['total_size'])

    return jsonify({'success': True, 'stats': stats}), 200


# ─── Error Handlers ─────────────────────────────────────────────────────────

@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': 'File is too large. Maximum size is 50 MB.'}), 413


@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Resource not found.'}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({'error': 'Internal server error.'}), 500


# ─── Main ────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("\n  ╔══════════════════════════════════════╗")
    print("  ║     File Organizer Pro — Server      ║")
    print("  ║     http://localhost:5050             ║")
    print("  ╚══════════════════════════════════════╝\n")
    app.run(debug=True, host='0.0.0.0', port=5050)
