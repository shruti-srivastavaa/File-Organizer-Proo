/**
 * File Organizer Pro — Frontend Application Logic
 * Handles file upload (auto-organize), search, open, download, delete.
 */

const API_BASE = window.location.origin;

// ─── DOM References ─────────────────────────────────────────────────────────

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const uploadZone        = $('#upload-zone');
const fileInput         = $('#file-input');
const browseBtn         = $('#browse-btn');
const progressContainer = $('#progress-container');
const progressFill      = $('#progress-fill');
const progressPercent   = $('#progress-percent');
const progressFilename  = $('#progress-filename');
const refreshBtn        = $('#refresh-btn');
const searchInput       = $('#search-input');
const categoryFilter    = $('#category-filter');
const categoriesGrid    = $('#categories-grid');
const searchResultsSection = $('#search-results-section');
const searchResultsGrid    = $('#search-results-grid');
const resultCount          = $('#result-count');
const toastContainer       = $('#toast-container');

// Stat elements
const statTotalFiles      = $('#stat-total-files');
const statCategoriesCount = $('#stat-categories-count');
const statTotalSize       = $('#stat-total-size');
const statUploadedCount   = $('#stat-uploaded-count');

// Session upload counter
let sessionUploadCount = 0;


// ─── Toast Notifications ────────────────────────────────────────────────────

/**
 * Show a toast notification.
 * @param {string} message - Notification text
 * @param {'success'|'error'|'warning'|'info'} type - Toast type
 * @param {number} duration - Duration in ms (default: 4000)
 */
function showToast(message, type = 'info', duration = 4000) {
    const icons = {
        success: 'check_circle',
        error: 'error',
        warning: 'warning',
        info: 'info'
    };

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <span class="material-icons-round">${icons[type]}</span>
        <span>${message}</span>
    `;

    toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.classList.add('removing');
        setTimeout(() => toast.remove(), 300);
    }, duration);
}


// ─── File Upload ────────────────────────────────────────────────────────────

// Drag-and-drop events
['dragenter', 'dragover'].forEach(event => {
    uploadZone.addEventListener(event, (e) => {
        e.preventDefault();
        e.stopPropagation();
        uploadZone.classList.add('drag-active');
    });
});

['dragleave', 'drop'].forEach(event => {
    uploadZone.addEventListener(event, (e) => {
        e.preventDefault();
        e.stopPropagation();
        uploadZone.classList.remove('drag-active');
    });
});

uploadZone.addEventListener('drop', (e) => {
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        uploadFiles(files);
    }
});

// Click to browse
uploadZone.addEventListener('click', (e) => {
    if (e.target !== browseBtn) {
        fileInput.click();
    }
});

browseBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    fileInput.click();
});

fileInput.addEventListener('change', () => {
    if (fileInput.files.length > 0) {
        uploadFiles(fileInput.files);
        fileInput.value = ''; // Reset so same file can be re-uploaded
    }
});

/**
 * Upload files to the server with progress tracking.
 * Files are auto-organized into category folders on the backend.
 * @param {FileList} files - Files to upload
 */
function uploadFiles(files) {
    const formData = new FormData();
    const fileNames = [];

    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
        fileNames.push(files[i].name);
    }

    // Show progress
    progressContainer.style.display = 'block';
    progressFilename.textContent = fileNames.length === 1
        ? `Uploading ${fileNames[0]}`
        : `Uploading ${fileNames.length} files...`;
    progressFill.style.width = '0%';
    progressPercent.textContent = '0%';

    const xhr = new XMLHttpRequest();

    xhr.upload.addEventListener('progress', (e) => {
        if (e.lengthComputable) {
            const percent = Math.round((e.loaded / e.total) * 100);
            progressFill.style.width = `${percent}%`;
            progressPercent.textContent = `${percent}%`;
        }
    });

    xhr.addEventListener('load', () => {
        if (xhr.status === 200) {
            const data = JSON.parse(xhr.responseText);
            const uploadedCount = data.uploaded ? data.uploaded.length : 0;
            const dupCount = data.duplicates ? data.duplicates.length : 0;

            if (uploadedCount > 0) {
                sessionUploadCount += uploadedCount;
                showToast(
                    `${uploadedCount} file(s) uploaded & organized!`,
                    'success'
                );
            }

            if (dupCount > 0) {
                showToast(
                    `${dupCount} duplicate file(s) skipped.`,
                    'warning'
                );
            }

            if (uploadedCount === 0 && dupCount === 0) {
                showToast('No files were uploaded.', 'info');
            }

            // Auto-refresh dashboard
            refreshDashboard();
        } else {
            try {
                const data = JSON.parse(xhr.responseText);
                showToast(data.error || 'Upload failed.', 'error');
            } catch {
                showToast('Upload failed.', 'error');
            }
        }

        // Hide progress after a short delay
        setTimeout(() => {
            progressContainer.style.display = 'none';
        }, 1500);
    });

    xhr.addEventListener('error', () => {
        showToast('Upload failed. Please try again.', 'error');
        progressContainer.style.display = 'none';
    });

    xhr.open('POST', `${API_BASE}/api/upload`);
    xhr.send(formData);
}


// ─── Refresh Dashboard ──────────────────────────────────────────────────────

refreshBtn.addEventListener('click', () => {
    refreshDashboard();
    showToast('Dashboard refreshed.', 'info');
});

/**
 * Refresh both stats and file list.
 */
function refreshDashboard() {
    loadStats();
    loadFiles();
}


// ─── Load Stats ─────────────────────────────────────────────────────────────

async function loadStats() {
    try {
        const res = await fetch(`${API_BASE}/api/stats`);
        const data = await res.json();

        if (data.success) {
            const s = data.stats;
            animateCounter(statTotalFiles, s.total_files);
            animateCounter(statCategoriesCount, Object.keys(s.categories).length);
            statTotalSize.textContent = s.total_size_formatted;
            animateCounter(statUploadedCount, sessionUploadCount);
        }
    } catch (err) {
        console.error('Failed to load stats:', err);
    }
}

/**
 * Animate a number counter from its current value to a target.
 */
function animateCounter(element, target) {
    const current = parseInt(element.textContent) || 0;
    if (current === target) return;

    const duration = 600;
    const start = performance.now();

    function update(now) {
        const elapsed = now - start;
        const progress = Math.min(elapsed / duration, 1);
        // Ease-out
        const eased = 1 - Math.pow(1 - progress, 3);
        element.textContent = Math.round(current + (target - current) * eased);
        if (progress < 1) requestAnimationFrame(update);
    }

    requestAnimationFrame(update);
}


// ─── Load Files ─────────────────────────────────────────────────────────────

async function loadFiles() {
    try {
        const res = await fetch(`${API_BASE}/api/files`);
        const data = await res.json();

        if (data.success) {
            renderCategories(data.categories);
        }
    } catch (err) {
        console.error('Failed to load files:', err);
    }
}

/**
 * Render organized file categories as cards with Open/Download/Delete buttons.
 */
function renderCategories(categories) {
    categoriesGrid.innerHTML = '';

    const categoryKeys = Object.keys(categories);

    if (categoryKeys.length === 0) {
        categoriesGrid.appendChild(createEmptyState());
        return;
    }

    // Category icon/class mapping
    const categoryMeta = {
        'Images':    { icon: 'image',        class: 'images' },
        'Videos':    { icon: 'videocam',     class: 'videos' },
        'Documents': { icon: 'description',  class: 'documents' },
        'Audio':     { icon: 'headphones',   class: 'audio' },
        'Others':    { icon: 'folder',       class: 'others' }
    };

    categoryKeys.forEach((catName, index) => {
        const files = categories[catName];
        const meta = categoryMeta[catName] || { icon: 'folder', class: 'others' };

        const card = document.createElement('div');
        card.className = 'category-card';
        card.style.animationDelay = `${index * 0.08}s`;

        card.innerHTML = `
            <div class="category-header">
                <div class="category-header-left">
                    <div class="category-icon ${meta.class}">
                        <span class="material-icons-round">${meta.icon}</span>
                    </div>
                    <div>
                        <div class="category-name">${catName}</div>
                        <div class="category-count">${files.length} file${files.length !== 1 ? 's' : ''}</div>
                    </div>
                </div>
                <span class="category-badge">${files.length}</span>
            </div>
            <div class="file-list">
                ${files.map((file, i) => renderFileItem(file, catName, i)).join('')}
            </div>
        `;

        categoriesGrid.appendChild(card);
    });
}

/**
 * Render a single file item row with Open, Download, Delete buttons.
 */
function renderFileItem(file, category, index) {
    const ext = file.filename.split('.').pop().toLowerCase();
    const icon = getFileIcon(ext);

    return `
        <div class="file-item" style="animation-delay: ${index * 0.05}s">
            <div class="file-info">
                <span class="material-icons-round file-type-icon">${icon}</span>
                <div class="file-details">
                    <div class="file-name" title="${escapeHtml(file.filename)}">${escapeHtml(file.filename)}</div>
                    <div class="file-size">${file.size}</div>
                </div>
            </div>
            <div class="file-actions">
                <button class="file-action-btn open"
                        onclick="openFile('${escapeAttr(category)}', '${escapeAttr(file.filename)}')"
                        title="Open in browser">
                    <span class="material-icons-round">open_in_new</span>
                </button>
                <button class="file-action-btn download"
                        onclick="downloadFile('${escapeAttr(category)}', '${escapeAttr(file.filename)}')"
                        title="Download">
                    <span class="material-icons-round">download</span>
                </button>
                <button class="file-action-btn delete"
                        onclick="deleteFile('${escapeAttr(category)}', '${escapeAttr(file.filename)}')"
                        title="Delete">
                    <span class="material-icons-round">delete</span>
                </button>
            </div>
        </div>
    `;
}

function createEmptyState() {
    const div = document.createElement('div');
    div.className = 'empty-state';
    div.innerHTML = `
        <span class="material-icons-round empty-icon">folder_off</span>
        <h3>No files yet</h3>
        <p>Upload files to get started — they'll be auto-organized into categories.</p>
    `;
    return div;
}


// ─── File Actions ───────────────────────────────────────────────────────────

/**
 * Open a file in a new browser tab (inline preview).
 */
function openFile(category, filename) {
    const url = `${API_BASE}/api/open/${encodeURIComponent(category)}/${encodeURIComponent(filename)}`;
    window.open(url, '_blank');
}

/**
 * Download a file from the server.
 */
function downloadFile(category, filename) {
    const url = `${API_BASE}/api/files/${encodeURIComponent(category)}/${encodeURIComponent(filename)}`;
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
}

/**
 * Delete a file and auto-refresh the dashboard.
 */
async function deleteFile(category, filename) {
    if (!confirm(`Delete "${filename}"?`)) return;

    try {
        const res = await fetch(
            `${API_BASE}/api/files/${encodeURIComponent(category)}/${encodeURIComponent(filename)}`,
            { method: 'DELETE' }
        );
        const data = await res.json();

        if (data.success) {
            showToast(`"${filename}" deleted.`, 'success');
            // Auto-refresh dashboard
            refreshDashboard();
        } else {
            showToast(data.error || 'Delete failed.', 'error');
        }
    } catch (err) {
        showToast('Error deleting file.', 'error');
        console.error(err);
    }
}


// ─── Search ─────────────────────────────────────────────────────────────────

let searchTimeout;

searchInput.addEventListener('input', () => {
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(performSearch, 350);
});

categoryFilter.addEventListener('change', performSearch);

async function performSearch() {
    const query = searchInput.value.trim();
    const category = categoryFilter.value;

    // If both are empty, show normal category view
    if (!query && !category) {
        searchResultsSection.style.display = 'none';
        document.querySelector('.categories-section').style.display = 'block';
        return;
    }

    try {
        const params = new URLSearchParams();
        if (query) params.set('q', query);
        if (category) params.set('category', category);

        const res = await fetch(`${API_BASE}/api/search?${params.toString()}`);
        const data = await res.json();

        if (data.success) {
            renderSearchResults(data.results, data.count);
        }
    } catch (err) {
        console.error('Search failed:', err);
    }
}

function renderSearchResults(results, count) {
    // Hide normal view, show search results
    document.querySelector('.categories-section').style.display = 'none';
    searchResultsSection.style.display = 'block';
    resultCount.textContent = `(${count} result${count !== 1 ? 's' : ''})`;

    searchResultsGrid.innerHTML = '';

    if (results.length === 0) {
        searchResultsGrid.innerHTML = `
            <div class="empty-state" style="grid-column: 1 / -1;">
                <span class="material-icons-round empty-icon">search_off</span>
                <h3>No results found</h3>
                <p>Try a different search term or category.</p>
            </div>
        `;
        return;
    }

    results.forEach((file) => {
        const ext = file.filename.split('.').pop().toLowerCase();
        const icon = getFileIcon(ext);
        const catClass = (file.category || 'others').toLowerCase();

        const item = document.createElement('div');
        item.className = 'search-result-item';
        item.innerHTML = `
            <div class="search-result-info">
                <span class="material-icons-round file-type-icon">${icon}</span>
                <div class="search-result-details">
                    <div class="search-result-name" title="${escapeHtml(file.filename)}">${escapeHtml(file.filename)}</div>
                    <div class="search-result-meta">
                        <span class="search-category-badge ${catClass}">${file.category}</span>
                        <span>${file.size}</span>
                    </div>
                </div>
            </div>
            <div class="file-actions" style="opacity: 1;">
                <button class="file-action-btn open"
                        onclick="openFile('${escapeAttr(file.category)}', '${escapeAttr(file.filename)}')"
                        title="Open in browser">
                    <span class="material-icons-round">open_in_new</span>
                </button>
                <button class="file-action-btn download"
                        onclick="downloadFile('${escapeAttr(file.category)}', '${escapeAttr(file.filename)}')"
                        title="Download">
                    <span class="material-icons-round">download</span>
                </button>
                <button class="file-action-btn delete"
                        onclick="deleteFile('${escapeAttr(file.category)}', '${escapeAttr(file.filename)}')"
                        title="Delete">
                    <span class="material-icons-round">delete</span>
                </button>
            </div>
        `;

        searchResultsGrid.appendChild(item);
    });
}


// ─── Utility Functions ──────────────────────────────────────────────────────

/**
 * Get a Material icon name for a file extension.
 */
function getFileIcon(ext) {
    const iconMap = {
        // Images
        jpg: 'image', jpeg: 'image', png: 'image', gif: 'gif',
        bmp: 'image', svg: 'image', webp: 'image', ico: 'image', tiff: 'image',
        // Videos
        mp4: 'movie', mkv: 'movie', avi: 'movie', mov: 'movie',
        wmv: 'movie', flv: 'movie', webm: 'movie',
        // Documents
        pdf: 'picture_as_pdf', doc: 'article', docx: 'article',
        txt: 'text_snippet', xlsx: 'table_chart', xls: 'table_chart',
        pptx: 'slideshow', ppt: 'slideshow', csv: 'table_chart',
        rtf: 'article', odt: 'article',
        // Audio
        mp3: 'headphones', wav: 'headphones', flac: 'headphones',
        aac: 'headphones', ogg: 'headphones', wma: 'headphones', m4a: 'headphones',
        // Code
        js: 'code', py: 'code', html: 'code', css: 'code',
        json: 'data_object', xml: 'code',
        // Archives
        zip: 'folder_zip', rar: 'folder_zip', tar: 'folder_zip', gz: 'folder_zip',
    };
    return iconMap[ext] || 'insert_drive_file';
}

/**
 * Escape HTML to prevent XSS.
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Escape a string for use in an HTML attribute (onclick handlers).
 */
function escapeAttr(text) {
    return text.replace(/'/g, "\\'").replace(/"/g, '\\"');
}


// ─── Initialization ─────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
    refreshDashboard();
});
