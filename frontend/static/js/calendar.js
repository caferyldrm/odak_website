/**
 * Odak - Takvim (Calendar View)
 * Görevleri aylık takvim grid'inde gösterir
 */

(function () {
    'use strict';

    const loadingEl = document.getElementById('calendar-loading');
    const contentEl = document.getElementById('calendar-content');
    const gridEl = document.getElementById('cal-grid');
    const monthTitle = document.getElementById('cal-month-title');
    const prevBtn = document.getElementById('cal-prev');
    const nextBtn = document.getElementById('cal-next');

    let currentYear = new Date().getFullYear();
    let currentMonth = new Date().getMonth(); // 0-indexed
    let allTasks = [];

    const MONTH_NAMES = [
        'Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran',
        'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'
    ];

    // ─── Görevleri Yükle ───
    async function loadAllTasks() {
        try {
            const goals = await api.getGoals();
            allTasks = [];

            for (const goal of goals) {
                if (goal.tasks) {
                    for (const task of goal.tasks) {
                        allTasks.push({
                            ...task,
                            goal_title: goal.title,
                        });
                    }
                }
            }
        } catch (err) {
            console.error('Görevler yüklenemedi:', err);
        }
    }

    // ─── Bir güne ait görevleri bul ───
    function getTasksForDate(dateStr) {
        return allTasks.filter(t => {
            // Due date match
            if (t.due_date === dateStr) return true;
            // Created date match (ISO string olabilir)
            if (t.created_at) {
                const created = t.created_at.slice(0, 10);
                if (created === dateStr) return true;
            }
            // Completed date match
            if (t.completed_at) {
                const completed = t.completed_at.slice(0, 10);
                if (completed === dateStr) return true;
            }
            return false;
        });
    }

    // ─── Takvimi Render Et ───
    function renderCalendar() {
        monthTitle.textContent = `${MONTH_NAMES[currentMonth]} ${currentYear}`;

        // Day headers korunur (HTML'de zaten var), sadece gün hücreleri temizle
        const headers = gridEl.querySelectorAll('.calendar-day-header');
        gridEl.innerHTML = '';
        headers.forEach(h => gridEl.appendChild(h.cloneNode(true)));

        // Ayın ilk günü (0=Pazar, 1=Pazartesi...)
        const firstDay = new Date(currentYear, currentMonth, 1).getDay();
        // Pazartesi'yi başlangıç yap (0=Pzt, 1=Sal ... 6=Paz)
        const startPad = firstDay === 0 ? 6 : firstDay - 1;

        // Ayın son günü
        const lastDate = new Date(currentYear, currentMonth + 1, 0).getDate();

        // Önceki ayın son günleri
        const prevLastDate = new Date(currentYear, currentMonth, 0).getDate();

        const today = new Date();
        const todayStr = today.toISOString().slice(0, 10);

        // Önceki ay günleri (padding)
        for (let i = startPad - 1; i >= 0; i--) {
            const day = prevLastDate - i;
            const cell = createDayCell(day, true, null);
            gridEl.appendChild(cell);
        }

        // Bu ayın günleri
        for (let d = 1; d <= lastDate; d++) {
            const dateStr = `${currentYear}-${String(currentMonth + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
            const isToday = dateStr === todayStr;
            const tasks = getTasksForDate(dateStr);
            const cell = createDayCell(d, false, tasks, isToday);
            gridEl.appendChild(cell);
        }

        // Sonraki ay günleri (grid'i doldur — toplam 42 hücre = 6 satır)
        const totalCells = startPad + lastDate;
        const remaining = totalCells <= 35 ? (35 - totalCells) : (42 - totalCells);
        for (let d = 1; d <= remaining; d++) {
            const cell = createDayCell(d, true, null);
            gridEl.appendChild(cell);
        }
    }

    function createDayCell(day, isOtherMonth, tasks, isToday = false) {
        const cell = document.createElement('div');
        cell.className = 'calendar-day';
        if (isOtherMonth) cell.classList.add('other-month');
        if (isToday) cell.classList.add('today');

        let html = `<div class="calendar-day-number">${day}</div>`;

        if (tasks && tasks.length > 0) {
            const maxShow = 3;
            const shown = tasks.slice(0, maxShow);

            for (const task of shown) {
                const cls = task.is_completed ? 'completed' : 'pending';
                const icon = task.is_completed ? '✓' : '○';
                html += `<div class="calendar-task-dot ${cls}" title="${task.title}">${icon} ${task.title}</div>`;
            }

            if (tasks.length > maxShow) {
                html += `<div class="calendar-task-dot pending" style="opacity: 0.6;">+${tasks.length - maxShow} daha</div>`;
            }
        }

        cell.innerHTML = html;
        return cell;
    }

    // ─── Event Listeners ───
    prevBtn.addEventListener('click', () => {
        currentMonth--;
        if (currentMonth < 0) {
            currentMonth = 11;
            currentYear--;
        }
        renderCalendar();
    });

    nextBtn.addEventListener('click', () => {
        currentMonth++;
        if (currentMonth > 11) {
            currentMonth = 0;
            currentYear++;
        }
        renderCalendar();
    });

    // ─── Init ───
    async function init() {
        if (!api.isAuthenticated()) {
            window.location.href = '/';
            return;
        }

        await loadNavbarUser();
        await loadAllTasks();

        loadingEl.style.display = 'none';
        contentEl.style.display = 'block';

        renderCalendar();
    }

    init();
})();
