/**
 * Odak - Başarımlar (Achievements)
 * Backend'den başarım verilerini çeker ve kartları oluşturur
 */

(function () {
    'use strict';

    const loadingEl = document.getElementById('achievements-loading');
    const contentEl = document.getElementById('achievements-content');
    const gridEl = document.getElementById('achievement-grid');
    const unlockedCountEl = document.getElementById('ach-unlocked-count');
    const totalCountEl = document.getElementById('ach-total-count');
    const progressPctEl = document.getElementById('ach-progress-pct');
    const progressBarEl = document.getElementById('ach-progress-bar');

    function renderAchievementCard(ach) {
        const pct = ach.target > 0 ? Math.round((ach.progress / ach.target) * 100) : 0;
        const statusClass = ach.unlocked ? 'unlocked' : 'locked';

        return `
            <div class="achievement-card ${statusClass}">
                ${ach.unlocked ? '<div class="achievement-unlocked-badge"><i class="bi bi-check-lg"></i></div>' : ''}
                <span class="achievement-icon">${ach.icon}</span>
                <div class="achievement-title">${ach.title}</div>
                <div class="achievement-desc">${ach.description}</div>
                <div class="achievement-progress-bar">
                    <div class="achievement-progress-fill" style="width: ${pct}%;"></div>
                </div>
                <div class="achievement-progress-label">${ach.progress} / ${ach.target}</div>
            </div>
        `;
    }

    async function loadAchievements() {
        if (!api.isAuthenticated()) {
            window.location.href = '/';
            return;
        }

        try {
            const data = await api.getAchievements();

            // Update header stats
            unlockedCountEl.textContent = data.unlocked_count;
            totalCountEl.textContent = data.total_count;

            const pct = data.total_count > 0
                ? Math.round((data.unlocked_count / data.total_count) * 100)
                : 0;
            progressPctEl.textContent = pct + '%';
            progressBarEl.style.width = pct + '%';

            // Render cards — unlocked first
            const sorted = [...data.achievements].sort((a, b) => {
                if (a.unlocked === b.unlocked) return 0;
                return a.unlocked ? -1 : 1;
            });

            gridEl.innerHTML = sorted.map(renderAchievementCard).join('');

            // Animate progress fills
            requestAnimationFrame(() => {
                gridEl.querySelectorAll('.achievement-progress-fill').forEach(bar => {
                    const width = bar.style.width;
                    bar.style.width = '0%';
                    requestAnimationFrame(() => {
                        bar.style.width = width;
                    });
                });
            });

            loadingEl.style.display = 'none';
            contentEl.style.display = 'block';

        } catch (err) {
            console.error('Başarımlar yüklenemedi:', err);
            loadingEl.innerHTML = `
                <div class="text-center py-5">
                    <i class="bi bi-exclamation-triangle fs-1 text-warning"></i>
                    <p class="mt-3 text-secondary">Başarımlar yüklenirken hata oluştu.</p>
                    <button class="btn btn-outline-secondary btn-sm mt-2" onclick="location.reload()">
                        <i class="bi bi-arrow-clockwise me-1"></i>Tekrar Dene
                    </button>
                </div>
            `;
        }
    }

    async function init() {
        await loadNavbarUser();
        await loadAchievements();
    }

    init();
})();
