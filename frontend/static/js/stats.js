/**
 * Odak - İstatistikler (Statistics)
 * Chart.js ile görsel grafikler ve detaylı analiz
 */

(function () {
    'use strict';

    const loadingEl = document.getElementById('stats-loading');
    const contentEl = document.getElementById('stats-content');

    // Chart.js defaults for dark theme
    if (typeof Chart !== 'undefined') {
        Chart.defaults.color = '#94a3b8';
        Chart.defaults.borderColor = 'rgba(55, 65, 100, 0.3)';
        Chart.defaults.font.family = "'Inter', system-ui, sans-serif";
    }

    // ─── Kategori Renkleri ───
    const CATEGORY_COLORS = {
        kariyer:  { bg: 'rgba(124, 58, 237, 0.7)',  border: '#7c3aed' },
        egitim:   { bg: 'rgba(6, 182, 212, 0.7)',   border: '#06b6d4' },
        saglik:   { bg: 'rgba(16, 185, 129, 0.7)',  border: '#10b981' },
        kisisel:  { bg: 'rgba(245, 158, 11, 0.7)',  border: '#f59e0b' },
        finans:   { bg: 'rgba(239, 68, 68, 0.7)',   border: '#ef4444' },
        diger:    { bg: 'rgba(99, 102, 241, 0.7)',   border: '#6366f1' },
        '':       { bg: 'rgba(148, 163, 184, 0.7)',  border: '#94a3b8' },
    };

    const CATEGORY_LABELS = {
        kariyer: '💼 Kariyer',
        egitim: '📚 Eğitim',
        saglik: '🏃 Sağlık',
        kisisel: '🌱 Kişisel',
        finans: '💰 Finans',
        diger: '📌 Diğer',
        '': '📌 Belirsiz'
    };

    async function loadStats() {
        if (!api.isAuthenticated()) {
            window.location.href = '/';
            return;
        }

        try {
            const [goals, user] = await Promise.all([
                api.getGoals(),
                api.getMe(),
            ]);

            // ─── Hesaplamalar ───
            let totalTasks = 0;
            let completedTasks = 0;
            const categoryCounts = {};
            const goalProgress = [];

            for (const goal of goals) {
                const cat = goal.category || '';
                categoryCounts[cat] = (categoryCounts[cat] || 0) + 1;

                const tasks = goal.tasks || [];
                const total = tasks.length;
                const done = tasks.filter(t => t.is_completed).length;
                totalTasks += total;
                completedTasks += done;

                goalProgress.push({
                    title: goal.title,
                    pct: total > 0 ? Math.round((done / total) * 100) : 0,
                    total,
                    done,
                });
            }

            const completionRate = totalTasks > 0
                ? Math.round((completedTasks / totalTasks) * 100)
                : 0;

            // ─── Update Quick Stats ───
            document.getElementById('stats-total-goals').textContent = goals.length;
            document.getElementById('stats-total-tasks').textContent = totalTasks;
            document.getElementById('stats-completion-rate').textContent = completionRate + '%';
            document.getElementById('stats-level').textContent = user.level;

            // ─── Detailed Grid ───
            const detailGrid = document.getElementById('stats-detail-grid');
            detailGrid.innerHTML = `
                <div class="stats-detail-item">
                    <div class="stats-detail-value">${user.xp}</div>
                    <div class="stats-detail-label">Toplam XP</div>
                </div>
                <div class="stats-detail-item">
                    <div class="stats-detail-value">${user.level}</div>
                    <div class="stats-detail-label">Seviye</div>
                </div>
                <div class="stats-detail-item">
                    <div class="stats-detail-value">${user.streak}</div>
                    <div class="stats-detail-label">Günlük Seri</div>
                </div>
                <div class="stats-detail-item">
                    <div class="stats-detail-value">${completedTasks}</div>
                    <div class="stats-detail-label">Tamamlanan</div>
                </div>
                <div class="stats-detail-item">
                    <div class="stats-detail-value">${totalTasks - completedTasks}</div>
                    <div class="stats-detail-label">Devam Eden</div>
                </div>
                <div class="stats-detail-item">
                    <div class="stats-detail-value">${goals.length}</div>
                    <div class="stats-detail-label">Hedef Sayısı</div>
                </div>
            `;

            // Show content
            loadingEl.style.display = 'none';
            contentEl.style.display = 'block';

            // ─── Charts (render after DOM visible) ───
            requestAnimationFrame(() => {
                renderCategoryChart(categoryCounts);
                renderProgressChart(goalProgress);
            });

        } catch (err) {
            console.error('İstatistikler yüklenemedi:', err);
            loadingEl.innerHTML = `
                <div class="text-center py-5">
                    <i class="bi bi-exclamation-triangle fs-1 text-warning"></i>
                    <p class="mt-3 text-secondary">İstatistikler yüklenirken hata oluştu.</p>
                    <button class="btn btn-outline-secondary btn-sm mt-2" onclick="location.reload()">
                        <i class="bi bi-arrow-clockwise me-1"></i>Tekrar Dene
                    </button>
                </div>
            `;
        }
    }

    // ─── Kategori Doughnut Chart ───
    function renderCategoryChart(categoryCounts) {
        const ctx = document.getElementById('chart-categories');
        if (!ctx) return;

        const labels = [];
        const data = [];
        const bgColors = [];
        const borderColors = [];

        for (const [cat, count] of Object.entries(categoryCounts)) {
            labels.push(CATEGORY_LABELS[cat] || cat || '📌 Belirsiz');
            data.push(count);
            const colors = CATEGORY_COLORS[cat] || CATEGORY_COLORS[''];
            bgColors.push(colors.bg);
            borderColors.push(colors.border);
        }

        if (labels.length === 0) {
            labels.push('Henüz hedef yok');
            data.push(1);
            bgColors.push('rgba(55, 65, 100, 0.3)');
            borderColors.push('rgba(55, 65, 100, 0.5)');
        }

        new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels,
                datasets: [{
                    data,
                    backgroundColor: bgColors,
                    borderColor: borderColors,
                    borderWidth: 2,
                    hoverOffset: 8,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '65%',
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 16,
                            usePointStyle: true,
                            pointStyleWidth: 12,
                            font: { size: 12, weight: 500 },
                        },
                    },
                    tooltip: {
                        backgroundColor: 'rgba(17, 20, 39, 0.95)',
                        borderColor: 'rgba(55, 65, 100, 0.4)',
                        borderWidth: 1,
                        titleFont: { weight: 600 },
                        padding: 12,
                        cornerRadius: 10,
                    },
                },
                animation: {
                    animateRotate: true,
                    duration: 1200,
                },
            },
        });
    }

    // ─── Hedef İlerleme Bar Chart ───
    function renderProgressChart(goalProgress) {
        const ctx = document.getElementById('chart-progress');
        if (!ctx) return;

        // Son 8 hedefi göster
        const goals = goalProgress.slice(-8);

        if (goals.length === 0) {
            // Boş state
            const parent = ctx.parentElement;
            parent.innerHTML = `
                <div class="text-center py-5">
                    <i class="bi bi-bar-chart fs-1 text-secondary" style="opacity: 0.3;"></i>
                    <p class="text-secondary mt-2 small">Henüz hedef oluşturmadın.</p>
                </div>
            `;
            return;
        }

        const labels = goals.map(g => g.title.length > 18 ? g.title.slice(0, 18) + '…' : g.title);
        const data = goals.map(g => g.pct);

        // Gradient colors based on completion
        const bgColors = data.map(pct => {
            if (pct >= 80) return 'rgba(16, 185, 129, 0.7)';
            if (pct >= 50) return 'rgba(6, 182, 212, 0.7)';
            if (pct >= 25) return 'rgba(245, 158, 11, 0.7)';
            return 'rgba(124, 58, 237, 0.7)';
        });

        const borderColors = data.map(pct => {
            if (pct >= 80) return '#10b981';
            if (pct >= 50) return '#06b6d4';
            if (pct >= 25) return '#f59e0b';
            return '#7c3aed';
        });

        new Chart(ctx, {
            type: 'bar',
            data: {
                labels,
                datasets: [{
                    label: 'İlerleme %',
                    data,
                    backgroundColor: bgColors,
                    borderColor: borderColors,
                    borderWidth: 1,
                    borderRadius: 6,
                    maxBarThickness: 40,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                indexAxis: 'y',
                scales: {
                    x: {
                        beginAtZero: true,
                        max: 100,
                        grid: {
                            color: 'rgba(55, 65, 100, 0.15)',
                        },
                        ticks: {
                            callback: v => v + '%',
                            font: { size: 11 },
                        },
                    },
                    y: {
                        grid: { display: false },
                        ticks: {
                            font: { size: 11, weight: 500 },
                        },
                    },
                },
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: 'rgba(17, 20, 39, 0.95)',
                        borderColor: 'rgba(55, 65, 100, 0.4)',
                        borderWidth: 1,
                        padding: 12,
                        cornerRadius: 10,
                        callbacks: {
                            label: ctx => {
                                const goal = goals[ctx.dataIndex];
                                return `${ctx.raw}% (${goal.done}/${goal.total} görev)`;
                            },
                        },
                    },
                },
                animation: {
                    duration: 1000,
                    easing: 'easeOutQuart',
                },
            },
        });
    }

    // ─── Init ───
    async function init() {
        await loadNavbarUser();
        await loadStats();
    }

    init();
})();
