/**
 * Odak - Pomodoro Timer
 * 25dk Odaklanma / 5dk Kısa Mola / 15dk Uzun Mola
 * LocalStorage ile istatistik takibi
 */

(function () {
    'use strict';

    // ─── Sabitler ───
    const MODES = {
        focus: { time: 25 * 60, label: 'Odaklanma', color: '#7c3aed' },
        short: { time: 5 * 60, label: 'Kısa Mola', color: '#06b6d4' },
        long:  { time: 15 * 60, label: 'Uzun Mola', color: '#10b981' },
    };

    const CIRCLE_LENGTH = 2 * Math.PI * 90; // ~565.48

    // ─── Durum ───
    let currentMode = 'focus';
    let timeLeft = MODES.focus.time;
    let totalTime = MODES.focus.time;
    let isRunning = false;
    let intervalId = null;
    let completedSessions = 0;

    // ─── DOM Elemanları ───
    const timeDisplay = document.getElementById('pomo-time');
    const modeLabel = document.getElementById('pomo-mode-label');
    const progressRing = document.getElementById('pomo-progress-ring');
    const startBtn = document.getElementById('pomo-start');
    const startIcon = document.getElementById('pomo-start-icon');
    const resetBtn = document.getElementById('pomo-reset');
    const skipBtn = document.getElementById('pomo-skip');
    const sessionDots = document.getElementById('pomo-session-dots');
    const sessionText = document.getElementById('pomo-session-text');
    const taskSelect = document.getElementById('pomo-task-select');
    const todayCount = document.getElementById('pomo-today-count');
    const todayMinutes = document.getElementById('pomo-today-minutes');
    const totalCount = document.getElementById('pomo-total-count');

    // ─── LocalStorage Helpers ───
    function getStats() {
        try {
            return JSON.parse(localStorage.getItem('odak_pomodoro_stats') || '{}');
        } catch { return {}; }
    }

    function saveStats(stats) {
        localStorage.setItem('odak_pomodoro_stats', JSON.stringify(stats));
    }

    function getTodayKey() {
        return new Date().toISOString().slice(0, 10);
    }

    function updateStatsDisplay() {
        const stats = getStats();
        const todayKey = getTodayKey();
        const todayData = stats[todayKey] || { count: 0, minutes: 0 };

        let allCount = 0;
        for (const key in stats) {
            allCount += stats[key].count || 0;
        }

        todayCount.textContent = todayData.count;
        todayMinutes.textContent = todayData.minutes + ' dk';
        totalCount.textContent = allCount;
    }

    function recordSession() {
        const stats = getStats();
        const todayKey = getTodayKey();
        if (!stats[todayKey]) stats[todayKey] = { count: 0, minutes: 0 };
        stats[todayKey].count += 1;
        stats[todayKey].minutes += MODES.focus.time / 60;
        saveStats(stats);
        updateStatsDisplay();
    }

    // ─── Timer Display ───
    function updateDisplay() {
        const mins = Math.floor(timeLeft / 60);
        const secs = timeLeft % 60;
        timeDisplay.textContent = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;

        // Progress ring
        const pct = 1 - (timeLeft / totalTime);
        const offset = CIRCLE_LENGTH * (1 - pct);
        progressRing.setAttribute('stroke-dashoffset', offset);

        // Page title
        document.title = `${timeDisplay.textContent} — ${MODES[currentMode].label} | Odak`;
    }

    // ─── Session Dots ───
    function updateSessionDots() {
        const dots = sessionDots.querySelectorAll('.pomodoro-session-dot');
        dots.forEach((dot, i) => {
            dot.classList.toggle('completed', i < completedSessions);
        });
        sessionText.textContent = `${completedSessions} / 4`;
    }

    // ─── Mode Switching ───
    function setMode(mode) {
        if (isRunning) stopTimer();

        currentMode = mode;
        timeLeft = MODES[mode].time;
        totalTime = MODES[mode].time;
        modeLabel.textContent = MODES[mode].label;

        // Update tab active state
        document.querySelectorAll('.pomodoro-mode-tab').forEach(tab => {
            tab.classList.toggle('active', tab.dataset.mode === mode);
        });

        updateDisplay();
    }

    // ─── Timer Controls ───
    function startTimer() {
        if (isRunning) {
            // Pause
            stopTimer();
            return;
        }

        isRunning = true;
        startIcon.className = 'bi bi-pause-fill';
        startBtn.classList.add('running');

        intervalId = setInterval(() => {
            timeLeft--;

            if (timeLeft <= 0) {
                stopTimer();
                onTimerComplete();
            }

            updateDisplay();
        }, 1000);
    }

    function stopTimer() {
        isRunning = false;
        startIcon.className = 'bi bi-play-fill';
        startBtn.classList.remove('running');

        if (intervalId) {
            clearInterval(intervalId);
            intervalId = null;
        }
    }

    function resetTimer() {
        stopTimer();
        timeLeft = MODES[currentMode].time;
        totalTime = MODES[currentMode].time;
        updateDisplay();
    }

    function skipTimer() {
        stopTimer();
        onTimerComplete();
    }

    function onTimerComplete() {
        // Play notification sound
        try {
            const audio = new AudioContext();
            const oscillator = audio.createOscillator();
            const gain = audio.createGain();
            oscillator.connect(gain);
            gain.connect(audio.destination);
            oscillator.frequency.value = 800;
            gain.gain.value = 0.3;
            oscillator.start();
            oscillator.stop(audio.currentTime + 0.3);
            setTimeout(() => {
                const osc2 = audio.createOscillator();
                const gain2 = audio.createGain();
                osc2.connect(gain2);
                gain2.connect(audio.destination);
                osc2.frequency.value = 1000;
                gain2.gain.value = 0.3;
                osc2.start();
                osc2.stop(audio.currentTime + 0.5);
            }, 350);
        } catch (e) { /* Audio not supported */ }

        // Browser notification
        if (Notification.permission === 'granted') {
            new Notification('🍅 Pomodoro Tamamlandı!', {
                body: currentMode === 'focus'
                    ? 'Harika iş! Mola zamanı.'
                    : 'Mola bitti. Tekrar odaklanma zamanı!',
                icon: '/static/icons/icon-192.png',
            });
        }

        if (currentMode === 'focus') {
            completedSessions++;
            recordSession();
            updateSessionDots();

            // Show toast
            showToast('🍅 Pomodoro tamamlandı! Tebrikler!', 'success');

            // Auto switch to break
            if (completedSessions % 4 === 0) {
                setMode('long');
            } else {
                setMode('short');
            }
        } else {
            showToast('⏰ Mola bitti! Odaklanma zamanı.', 'info');
            setMode('focus');
        }
    }

    // ─── Görev Listesini Yükle ───
    async function loadTasks() {
        if (!api.isAuthenticated()) return;

        try {
            const goals = await api.getGoals();
            let hasOptions = false;

            for (const goal of goals) {
                if (goal.tasks && goal.tasks.length > 0) {
                    const optgroup = document.createElement('optgroup');
                    optgroup.label = `🎯 ${goal.title}`;

                    for (const task of goal.tasks) {
                        if (!task.is_completed) {
                            const option = document.createElement('option');
                            option.value = task.id;
                            option.textContent = task.title;
                            optgroup.appendChild(option);
                            hasOptions = true;
                        }
                    }

                    if (optgroup.children.length > 0) {
                        taskSelect.appendChild(optgroup);
                    }
                }
            }

            if (!hasOptions) {
                const opt = document.createElement('option');
                opt.disabled = true;
                opt.textContent = '— Tamamlanmamış görev yok —';
                taskSelect.appendChild(opt);
            }
        } catch (err) {
            console.warn('Görevler yüklenemedi:', err);
        }
    }

    // ─── Event Listeners ───
    startBtn.addEventListener('click', startTimer);
    resetBtn.addEventListener('click', resetTimer);
    skipBtn.addEventListener('click', skipTimer);

    document.querySelectorAll('.pomodoro-mode-tab').forEach(tab => {
        tab.addEventListener('click', () => setMode(tab.dataset.mode));
    });

    // ─── Init ───
    async function init() {
        // Request notification permission
        if ('Notification' in window && Notification.permission === 'default') {
            Notification.requestPermission();
        }

        updateDisplay();
        updateSessionDots();
        updateStatsDisplay();

        if (api.isAuthenticated()) {
            await loadNavbarUser();
            await loadTasks();
        }
    }

    init();
})();
