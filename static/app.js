/**
 * VMS — Visitor Management System Frontend Logic
 * Handles API calls, navigation, camera, real-time clock, and UI interactions.
 */

const API = '';
let cameraStream = null;
let capturedPhotoData = null;
let autoRefreshInterval = null;

// ─── Navigation ─────────────────────────────────────────────────────

function navigateTo(page) {
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    const target = document.getElementById('page-' + page);
    const navBtn = document.getElementById('nav-' + page);
    if (target) target.classList.add('active');
    if (navBtn) navBtn.classList.add('active');

    // Close mobile sidebar
    document.getElementById('sidebar').classList.remove('open');

    // Load data for the page
    if (page === 'dashboard') loadDashboard();
    else if (page === 'active') loadActiveVisitors();
    else if (page === 'history') loadHistory();
}

document.querySelectorAll('.nav-item').forEach(btn => {
    btn.addEventListener('click', () => navigateTo(btn.dataset.page));
});

// Mobile hamburger
document.getElementById('hamburger-btn').addEventListener('click', () => {
    document.getElementById('sidebar').classList.toggle('open');
});

// ─── Live Clock ─────────────────────────────────────────────────────

function updateClock() {
    const now = new Date();
    const time = now.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: true });
    const date = now.toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'short', year: 'numeric' });
    document.getElementById('live-clock').textContent = time;
    document.getElementById('live-date').textContent = date;
}
setInterval(updateClock, 1000);
updateClock();

// ─── Toast Notifications ────────────────────────────────────────────

function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const icons = { success: '✅', error: '❌', info: 'ℹ️' };
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `<span>${icons[type] || 'ℹ️'}</span><span>${message}</span>`;
    container.appendChild(toast);
    setTimeout(() => { toast.style.opacity = '0'; toast.style.transform = 'translateX(100%)'; setTimeout(() => toast.remove(), 400); }, 4000);
}

// ─── Formatting Helpers ─────────────────────────────────────────────

function formatDateTime(isoStr) {
    if (!isoStr) return '—';
    const d = new Date(isoStr);
    return d.toLocaleString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: true });
}

function formatTime(isoStr) {
    if (!isoStr) return '—';
    return new Date(isoStr).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: true });
}

function formatDuration(minutes) {
    if (minutes == null || minutes === undefined) return '—';
    if (minutes < 60) return `${Math.round(minutes)} min`;
    const h = Math.floor(minutes / 60);
    const m = Math.round(minutes % 60);
    return `${h}h ${m}m`;
}

function getElapsedTime(entryTimeStr) {
    const entry = new Date(entryTimeStr);
    const now = new Date();
    const diffMs = now - entry;
    const mins = Math.floor(diffMs / 60000);
    if (mins < 60) return `${mins} min`;
    const h = Math.floor(mins / 60);
    const m = mins % 60;
    return `${h}h ${m}m`;
}

function statusBadge(status) {
    const cls = status === 'ACTIVE' ? 'status-active' : 'status-completed';
    return `<span class="status-badge ${cls}">${status}</span>`;
}

// ─── API Calls ──────────────────────────────────────────────────────

async function apiGet(url) {
    const res = await fetch(API + url);
    if (!res.ok) { const err = await res.json().catch(() => ({})); throw new Error(err.detail || `HTTP ${res.status}`); }
    return res.json();
}

async function apiPost(url, data) {
    const res = await fetch(API + url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    if (!res.ok) { const err = await res.json().catch(() => ({})); throw new Error(err.detail || `HTTP ${res.status}`); }
    return res.json();
}

async function apiPut(url) {
    const res = await fetch(API + url, { method: 'PUT' });
    if (!res.ok) { const err = await res.json().catch(() => ({})); throw new Error(err.detail || `HTTP ${res.status}`); }
    return res.json();
}

// ─── Dashboard ──────────────────────────────────────────────────────

async function loadDashboard() {
    try {
        const [stats, visits] = await Promise.all([apiGet('/api/dashboard/stats'), apiGet('/api/visits?limit=15')]);
        document.getElementById('stat-active').textContent = stats.currently_active;
        document.getElementById('stat-today').textContent = stats.total_visitors_today;
        document.getElementById('stat-checkout').textContent = stats.checked_out_today;
        document.getElementById('stat-total').textContent = stats.total_all_time;

        const tbody = document.getElementById('recent-table-body');
        if (visits.length === 0) {
            tbody.innerHTML = '<tr class="empty-row"><td colspan="7">No visits yet. Start by checking in a visitor!</td></tr>';
        } else {
            tbody.innerHTML = visits.map(v => `
                <tr>
                    <td><strong>${v.visitor_name}</strong></td>
                    <td>${v.host_name}</td>
                    <td>${v.purpose}</td>
                    <td>${formatDateTime(v.entry_time)}</td>
                    <td>${v.exit_time ? formatDateTime(v.exit_time) : '—'}</td>
                    <td>${v.duration_minutes ? formatDuration(v.duration_minutes) : (v.status === 'ACTIVE' ? getElapsedTime(v.entry_time) : '—')}</td>
                    <td>${statusBadge(v.status)}</td>
                </tr>
            `).join('');
        }
    } catch (err) {
        showToast('Failed to load dashboard: ' + err.message, 'error');
    }
}

// ─── Check-In ───────────────────────────────────────────────────────

document.getElementById('checkin-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = document.getElementById('checkin-submit-btn');
    btn.disabled = true; btn.textContent = 'Processing...';

    const data = {
        full_name: document.getElementById('ci-name').value.trim(),
        phone_number: document.getElementById('ci-phone').value.trim(),
        email: document.getElementById('ci-email').value.trim() || null,
        host_name: document.getElementById('ci-host').value.trim(),
        purpose: document.getElementById('ci-purpose').value,
        photo_url: capturedPhotoData || null,
    };

    try {
        const result = await apiPost('/api/checkin', data);
        // Show success card
        document.querySelector('.checkin-form-card').style.display = 'none';
        const successCard = document.getElementById('checkin-success');
        successCard.style.display = 'block';
        document.getElementById('success-badge').textContent = result.badge_number || '—';
        document.getElementById('success-name').textContent = result.visitor_name;
        document.getElementById('success-host').textContent = result.host_name;
        document.getElementById('success-time').textContent = formatDateTime(result.entry_time);
        if (result.qr_code) {
            document.getElementById('qr-image').src = 'data:image/png;base64,' + result.qr_code;
            document.getElementById('qr-display').style.display = 'block';
        }
        showToast(result.message, 'success');
        stopCamera();
    } catch (err) {
        showToast(err.message, 'error');
    } finally {
        btn.disabled = false; btn.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><line x1="19" y1="8" x2="19" y2="14"/><line x1="22" y1="11" x2="16" y2="11"/></svg> Check In Visitor`;
    }
});

function resetCheckin() {
    document.getElementById('checkin-form').reset();
    document.querySelector('.checkin-form-card').style.display = 'block';
    document.getElementById('checkin-success').style.display = 'none';
    capturedPhotoData = null;
    document.getElementById('captured-photo').style.display = 'none';
    document.getElementById('camera-preview').style.display = 'none';
    document.getElementById('start-camera-btn').style.display = 'inline-flex';
    document.getElementById('capture-btn').style.display = 'none';
    document.getElementById('retake-btn').style.display = 'none';
}

async function lookupVisitor() {
    const phone = document.getElementById('ci-phone').value.trim();
    if (!phone) { showToast('Enter a phone number first', 'info'); return; }
    try {
        const visitor = await apiGet('/api/visitors/search?phone=' + encodeURIComponent(phone));
        document.getElementById('ci-name').value = visitor.full_name;
        if (visitor.email) document.getElementById('ci-email').value = visitor.email;
        showToast('Returning visitor found! Details auto-filled.', 'success');
    } catch {
        showToast('No previous record for this number. New visitor!', 'info');
    }
}

// ─── Camera / Photo Capture ─────────────────────────────────────────

async function startCamera() {
    try {
        cameraStream = await navigator.mediaDevices.getUserMedia({ video: { width: 320, height: 240, facingMode: 'user' } });
        const video = document.getElementById('camera-preview');
        video.srcObject = cameraStream;
        video.style.display = 'block';
        document.getElementById('start-camera-btn').style.display = 'none';
        document.getElementById('capture-btn').style.display = 'inline-flex';
    } catch {
        showToast('Camera access denied or unavailable.', 'error');
    }
}

function capturePhoto() {
    const video = document.getElementById('camera-preview');
    const canvas = document.getElementById('camera-canvas');
    const img = document.getElementById('captured-photo');
    canvas.width = video.videoWidth; canvas.height = video.videoHeight;
    canvas.getContext('2d').drawImage(video, 0, 0);
    capturedPhotoData = canvas.toDataURL('image/jpeg', 0.7);
    img.src = capturedPhotoData; img.style.display = 'block';
    video.style.display = 'none';
    document.getElementById('capture-btn').style.display = 'none';
    document.getElementById('retake-btn').style.display = 'inline-flex';
    stopCamera();
}

function retakePhoto() {
    capturedPhotoData = null;
    document.getElementById('captured-photo').style.display = 'none';
    document.getElementById('retake-btn').style.display = 'none';
    startCamera();
}

function stopCamera() {
    if (cameraStream) { cameraStream.getTracks().forEach(t => t.stop()); cameraStream = null; }
}

// ─── Active Visitors ────────────────────────────────────────────────

async function loadActiveVisitors() {
    try {
        const visits = await apiGet('/api/active-visits');
        const tbody = document.getElementById('active-table-body');
        if (visits.length === 0) {
            tbody.innerHTML = '<tr class="empty-row"><td colspan="8">No active visitors at the moment.</td></tr>';
        } else {
            tbody.innerHTML = visits.map(v => `
                <tr>
                    <td><span class="status-badge status-active" style="font-size:10px;">${v.badge_number || '—'}</span></td>
                    <td><strong>${v.visitor_name}</strong></td>
                    <td>${v.visitor_phone}</td>
                    <td>${v.host_name}</td>
                    <td>${v.purpose}</td>
                    <td>${formatDateTime(v.entry_time)}</td>
                    <td>${getElapsedTime(v.entry_time)}</td>
                    <td><button class="btn btn-danger btn-sm" onclick="confirmCheckout(${v.log_id}, '${v.visitor_name.replace(/'/g, "\\'")}', '${formatTime(v.entry_time)}')">Check Out</button></td>
                </tr>
            `).join('');
        }
    } catch (err) {
        showToast('Failed to load active visitors: ' + err.message, 'error');
    }
}

// ─── Checkout Modal ─────────────────────────────────────────────────

let checkoutLogId = null;

function confirmCheckout(logId, name, entryTime) {
    checkoutLogId = logId;
    document.getElementById('modal-visitor-name').textContent = name;
    document.getElementById('modal-details').innerHTML = `<p>Entry Time: <strong>${entryTime}</strong></p><p>This will stamp the current time as exit time.</p>`;
    document.getElementById('checkout-modal').style.display = 'flex';
}

function closeModal() {
    document.getElementById('checkout-modal').style.display = 'none';
    checkoutLogId = null;
}

document.getElementById('modal-confirm-btn').addEventListener('click', async () => {
    if (!checkoutLogId) return;
    const btn = document.getElementById('modal-confirm-btn');
    btn.disabled = true; btn.textContent = 'Processing...';
    try {
        const result = await apiPut('/api/checkout/' + checkoutLogId);
        showToast(`${result.visitor_name} checked out. Duration: ${formatDuration(result.duration_minutes)}`, 'success');
        closeModal();
        loadActiveVisitors();
        loadDashboard();
    } catch (err) {
        showToast(err.message, 'error');
    } finally {
        btn.disabled = false; btn.textContent = 'Confirm Check-Out';
    }
});

// Close modal on overlay click
document.getElementById('checkout-modal').addEventListener('click', (e) => {
    if (e.target === document.getElementById('checkout-modal')) closeModal();
});

// ─── Visit History ──────────────────────────────────────────────────

async function loadHistory() {
    const search = document.getElementById('filter-search').value.trim();
    const status = document.getElementById('filter-status').value;
    const date = document.getElementById('filter-date').value;
    let url = '/api/visits?limit=200';
    if (search) url += '&search=' + encodeURIComponent(search);
    if (status) url += '&status=' + encodeURIComponent(status);
    if (date) url += '&date=' + encodeURIComponent(date);

    try {
        const visits = await apiGet(url);
        const tbody = document.getElementById('history-table-body');
        if (visits.length === 0) {
            tbody.innerHTML = '<tr class="empty-row"><td colspan="9">No visit records found.</td></tr>';
        } else {
            tbody.innerHTML = visits.map(v => `
                <tr>
                    <td>${v.log_id}</td>
                    <td><strong>${v.visitor_name}</strong></td>
                    <td>${v.visitor_phone}</td>
                    <td>${v.host_name}</td>
                    <td>${v.purpose}</td>
                    <td>${formatDateTime(v.entry_time)}</td>
                    <td>${v.exit_time ? formatDateTime(v.exit_time) : '—'}</td>
                    <td>${v.duration_minutes ? formatDuration(v.duration_minutes) : '—'}</td>
                    <td>${statusBadge(v.status)}</td>
                </tr>
            `).join('');
        }
    } catch (err) {
        showToast('Failed to load history: ' + err.message, 'error');
    }
}

function clearFilters() {
    document.getElementById('filter-search').value = '';
    document.getElementById('filter-status').value = '';
    document.getElementById('filter-date').value = '';
    loadHistory();
}

// ─── Auto-refresh active visitors every 30s ─────────────────────────

function startAutoRefresh() {
    if (autoRefreshInterval) clearInterval(autoRefreshInterval);
    autoRefreshInterval = setInterval(() => {
        const activePage = document.querySelector('.page.active');
        if (activePage && activePage.id === 'page-active') loadActiveVisitors();
        if (activePage && activePage.id === 'page-dashboard') loadDashboard();
    }, 30000);
}

// ─── Initialize ─────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
    startAutoRefresh();
});
