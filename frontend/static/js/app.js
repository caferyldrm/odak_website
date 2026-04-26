/**
 * Odak - Ana Uygulama Script
 * Bootstrap 5 Toast bildirimleri, şifre göster/gizle ve
 * genel uygulama yardımcı fonksiyonları
 */

// ─── Bootstrap Toast Bildirimi ───
function showToast(message, type = 'info', duration = 4000) {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const icons = {
        success: 'bi-check-circle-fill',
        error:   'bi-exclamation-triangle-fill',
        warning: 'bi-exclamation-circle-fill',
        info:    'bi-info-circle-fill',
    };

    const colors = {
        success: 'text-success',
        error:   'text-danger',
        warning: 'text-warning',
        info:    'text-info',
    };

    const toastId = 'toast-' + Date.now();
    const html = `
        <div id="${toastId}" class="toast odak-toast toast-${type} align-items-center" role="alert" aria-live="assertive" aria-atomic="true"
             data-bs-delay="${duration}">
            <div class="d-flex">
                <div class="toast-body d-flex align-items-center gap-2">
                    <i class="bi ${icons[type] || icons.info} ${colors[type] || colors.info} fs-5"></i>
                    <span>${message}</span>
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        </div>
    `;

    container.insertAdjacentHTML('beforeend', html);
    const toastEl = document.getElementById(toastId);
    const bsToast = new bootstrap.Toast(toastEl);
    bsToast.show();

    // DOM temizliği
    toastEl.addEventListener('hidden.bs.toast', () => toastEl.remove());
}

// ─── Şifre Göster/Gizle ───
function togglePasswordVisibility(btn, inputId) {
    const input = document.getElementById(inputId);
    const icon = btn.querySelector('i');

    if (input.type === 'password') {
        input.type = 'text';
        icon.classList.replace('bi-eye', 'bi-eye-slash');
    } else {
        input.type = 'password';
        icon.classList.replace('bi-eye-slash', 'bi-eye');
    }
}

// ─── Bootstrap Form Validation Helper ───
function setupFormValidation(formId, onValidSubmit) {
    const form = document.getElementById(formId);
    if (!form) return;

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        event.stopPropagation();

        if (form.checkValidity()) {
            await onValidSubmit(event);
        }

        form.classList.add('was-validated');
    });
}

// ─── Loading Button State ───
function setButtonLoading(btnId, loading) {
    const btn = document.getElementById(btnId);
    if (!btn) return;

    const textEl = btn.querySelector('[id$="-btn-text"]') || btn.querySelector('span:first-child');
    const spinnerEl = btn.querySelector('[id$="-spinner"]') || btn.querySelector('.spinner-border');

    if (loading) {
        btn.disabled = true;
        if (textEl) textEl.classList.add('d-none');
        if (spinnerEl) spinnerEl.classList.remove('d-none');
    } else {
        btn.disabled = false;
        if (textEl) textEl.classList.remove('d-none');
        if (spinnerEl) spinnerEl.classList.add('d-none');
    }
}

// ─── Navbar User Area Güncelleme ───
async function loadNavbarUser() {
    if (!api.isAuthenticated()) return;

    try {
        const user = await api.getMe();

        // Show user area
        const userArea = document.getElementById('nav-user-area');
        if (userArea) userArea.classList.remove('d-none');

        // Update values
        const setInner = (id, val) => {
            const el = document.getElementById(id);
            if (el) el.textContent = val;
        };

        setInner('nav-streak-val', user.streak);
        setInner('nav-level-val', user.level);
        setInner('nav-username', user.username);
        setInner('nav-avatar', user.username.charAt(0).toUpperCase());

        return user;
    } catch (error) {
        if (error.status === 401) {
            api.logout();
        }
        return null;
    }
}

// ─── Service Worker Kaydı ───
if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/static/sw.js').catch(() => {
        console.log('Service Worker kaydedilemedi.');
    });
}

// ─── Aktif Navbar Linki ───
document.addEventListener('DOMContentLoaded', () => {
    const path = window.location.pathname;
    const links = {
        '/dashboard': 'nav-link-dashboard',
        '/ai-koc': 'nav-link-ai-koc',
    };

    // Direct links
    for (const [route, id] of Object.entries(links)) {
        const el = document.getElementById(id);
        if (el) {
            if (path === route) {
                el.classList.add('active');
            } else {
                el.classList.remove('active');
            }
        }
    }

    // Araçlar dropdown — alt sayfa aktifse dropdown'u da highlight et
    const toolRoutes = ['/pomodoro', '/takvim', '/istatistik', '/basarimlar'];
    if (toolRoutes.includes(path)) {
        const dropdownToggle = document.getElementById('nav-link-araclar');
        if (dropdownToggle) dropdownToggle.classList.add('active');

        // Alt menüdeki ilgili linki de aktif yap
        const subLink = document.getElementById('nav-link-' + path.substring(1));
        if (subLink) subLink.classList.add('active');
    }
});

// ─── Confirmation Modal Helper ───
function showConfirmModal(title, message, onConfirm) {
    // Mevcut modal varsa kaldır
    let existing = document.getElementById('odak-confirm-modal');
    if (existing) {
        try { bootstrap.Modal.getInstance(existing)?.dispose(); } catch(e) {}
        existing.remove();
    }

    const modalId = 'odak-confirm-modal';
    const confirmBtnId = 'odak-confirm-btn-' + Date.now();

    const html = `
        <div class="modal fade" id="${modalId}" tabindex="-1" style="z-index: 1100;">
            <div class="modal-dialog modal-dialog-centered modal-sm">
                <div class="modal-content odak-modal">
                    <div class="modal-header border-bottom border-secondary-subtle">
                        <h6 class="modal-title fw-semibold">${title}</h6>
                        <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <p class="text-secondary mb-0">${message}</p>
                    </div>
                    <div class="modal-footer border-top border-secondary-subtle">
                        <button type="button" class="btn btn-sm btn-outline-secondary" data-bs-dismiss="modal">İptal</button>
                        <button type="button" class="btn btn-sm btn-danger" id="${confirmBtnId}">Onayla</button>
                    </div>
                </div>
            </div>
        </div>
    `;

    document.body.insertAdjacentHTML('beforeend', html);
    const modalEl = document.getElementById(modalId);
    const modal = new bootstrap.Modal(modalEl, { backdrop: 'static' });

    const confirmBtn = document.getElementById(confirmBtnId);
    confirmBtn.addEventListener('click', async () => {
        confirmBtn.disabled = true;
        confirmBtn.textContent = '...';
        try {
            modal.hide();
            await onConfirm();
        } catch (err) {
            console.error('Confirm action failed:', err);
        }
    });

    modalEl.addEventListener('hidden.bs.modal', () => {
        try { modal.dispose(); } catch(e) {}
        modalEl.remove();
    });

    modal.show();
}
