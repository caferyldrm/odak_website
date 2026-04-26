/**
 * Odak - AI Koç Sayfası
 * Chat (hafıza destekli), Insights, Weekly Report ve Coach analiz yönetimi
 */

document.addEventListener('DOMContentLoaded', () => {
    if (!api.isAuthenticated()) {
        window.location.href = '/';
        return;
    }
    initCoachPage();
});

// ─── Cache: Insights ve Report sadece 1 kez yüklenir ───
let insightsLoaded = false;
let reportLoaded = false;

// ─── Sayfa Başlatma ───
async function initCoachPage() {
    try {
        const user = await loadNavbarUser();
        if (!user) return;

        // Coach analiz API'sini çağır
        const analysis = await api.get('/coach/analyze');

        // Loading'i kaldır, içeriği göster
        document.getElementById('coach-loading').classList.add('d-none');
        document.getElementById('coach-content').classList.remove('d-none');

        // Durum kartını güncelle
        renderStatusCard(analysis);

        // Sağ panel istatistikleri
        renderSideStats(analysis, user);

        // Hedef detay kartları
        renderGoalDetails(analysis.goals_analysis);

        // İpucu
        document.getElementById('coach-tip').textContent = analysis.tip;

        // Tab sistemini başlat
        initTabs();

        // Chat'i başlat
        initChat();

        // Sohbet geçmişini yükle
        await loadChatHistory();

    } catch (error) {
        console.error('Coach analizi yüklenemedi:', error);
        document.getElementById('coach-loading').innerHTML = `
            <i class="bi bi-exclamation-circle text-danger fs-1 mb-3 d-block"></i>
            <p class="text-danger">Analiz yüklenemedi. Lütfen sayfayı yenileyin.</p>
        `;
    }
}

// ─── Durum Kartı ───
function renderStatusCard(analysis) {
    const statusColors = {
        good:     { badge: 'bg-success', label: 'İyi Gidiyor' },
        slowing:  { badge: 'bg-warning text-dark', label: 'Aksama Var' },
        critical: { badge: 'bg-danger', label: 'Kritik Durum' },
        no_goals: { badge: 'bg-info', label: 'Başlangıç' },
    };

    const colors = statusColors[analysis.status] || statusColors.no_goals;

    document.getElementById('coach-emoji').textContent = analysis.emoji || '🤖';

    const badge = document.getElementById('coach-status-badge');
    badge.className = `badge rounded-pill fs-6 ${colors.badge}`;
    badge.textContent = colors.label;

    document.getElementById('coach-message').textContent = analysis.message;
}

// ─── Sağ Panel İstatistikleri ───
function renderSideStats(analysis, user) {
    document.getElementById('overall-pct').textContent = `${analysis.overall_progress}%`;
    document.getElementById('overall-bar').style.width = `${analysis.overall_progress}%`;

    document.getElementById('side-total-tasks').textContent = analysis.total_tasks;
    document.getElementById('side-completed').textContent = analysis.completed_tasks;
    document.getElementById('side-remaining').textContent = analysis.total_tasks - analysis.completed_tasks;

    document.getElementById('side-level').textContent = user.level;
    document.getElementById('side-xp').textContent = user.xp;
    const xpForLevel = user.level * 100;
    const xpPct = Math.min((user.xp % xpForLevel) / xpForLevel * 100, 100);
    document.getElementById('side-xp-bar').style.width = `${xpPct}%`;

    document.getElementById('side-streak').textContent = user.streak;
}

// ═══════════════════════════════════════
//  TAB SİSTEMİ
// ═══════════════════════════════════════
function initTabs() {
    document.querySelectorAll('.coach-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            const tabName = tab.dataset.tab;

            // Tüm tab butonlarından active kaldır
            document.querySelectorAll('.coach-tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');

            // Tüm tab content'lerinden active kaldır
            document.querySelectorAll('.coach-tab-content').forEach(c => c.classList.remove('active'));
            document.getElementById(`tab-${tabName}`).classList.add('active');

            // Lazy load
            if (tabName === 'insights' && !insightsLoaded) {
                loadInsights();
            }
            if (tabName === 'report' && !reportLoaded) {
                loadWeeklyReport();
            }
        });
    });
}

// ═══════════════════════════════════════
//  CHAT SİSTEMİ — HAFIZA DESTEKLİ
// ═══════════════════════════════════════
function initChat() {
    const input = document.getElementById('chat-input');
    const sendBtn = document.getElementById('chat-send-btn');

    // Enter ile gönder (Shift+Enter yeni satır)
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendChatMessage();
        }
    });

    // Auto-resize textarea
    input.addEventListener('input', () => {
        input.style.height = 'auto';
        input.style.height = Math.min(input.scrollHeight, 80) + 'px';
    });

    sendBtn.addEventListener('click', sendChatMessage);

    // Quick action butonları
    document.querySelectorAll('.chat-quick-action').forEach(btn => {
        btn.addEventListener('click', () => {
            const msg = btn.dataset.message;
            if (msg) {
                document.getElementById('chat-input').value = msg;
                sendChatMessage();
            }
        });
    });

    // Sohbet temizle butonu
    const clearBtn = document.getElementById('chat-clear-btn');
    if (clearBtn) {
        clearBtn.addEventListener('click', clearChatHistory);
    }
}

// ─── Sohbet Geçmişini Yükle ───
async function loadChatHistory() {
    try {
        const data = await api.getChatHistory();
        if (data.messages && data.messages.length > 0) {
            // Varsayılan hoş geldin mesajını kaldır (sadece geçmiş varsa)
            const messagesArea = document.getElementById('chat-messages');
            const welcomeMsg = messagesArea.querySelector('.chat-bubble-ai');
            
            // Geçmiş mesajları ekle
            data.messages.forEach(msg => {
                appendChatBubble(msg.content, msg.role === 'user' ? 'user' : 'ai', msg.timestamp);
            });

            // Otomatik scroll
            messagesArea.scrollTop = messagesArea.scrollHeight;
        }
    } catch (error) {
        console.error('Sohbet geçmişi yüklenemedi:', error);
    }
}

// ─── Sohbet Geçmişini Temizle ───
async function clearChatHistory() {
    if (!confirm('Tüm sohbet geçmişini silmek istediğine emin misin?')) return;

    try {
        await api.clearChatHistory();
        const messagesArea = document.getElementById('chat-messages');
        // Tüm mesajları sil, sadece hoş geldin mesajını bırak
        messagesArea.innerHTML = `
            <div class="chat-bubble chat-bubble-ai">
                <div class="chat-avatar">
                    <i class="bi bi-robot"></i> Odak AI Koç
                </div>
                <div>Sohbet geçmişi temizlendi. 🔄 Yeni bir konuşmaya başlayalım! Ne sormak istersin?</div>
            </div>
        `;
    } catch (error) {
        console.error('Sohbet temizleme hatası:', error);
    }
}

async function sendChatMessage() {
    const input = document.getElementById('chat-input');
    const sendBtn = document.getElementById('chat-send-btn');
    const messagesArea = document.getElementById('chat-messages');
    const message = input.value.trim();

    if (!message) return;

    // Kullanıcı mesaj baloncuğu ekle
    appendChatBubble(message, 'user');

    // Input'u temizle
    input.value = '';
    input.style.height = 'auto';
    sendBtn.disabled = true;

    // Typing indicator göster
    const typingEl = showTypingIndicator();

    try {
        const data = await api.sendChatMessage(message);

        // Typing indicator kaldır
        typingEl.remove();

        // AI cevabını göster
        appendChatBubble(data.response, 'ai', data.timestamp);

    } catch (error) {
        typingEl.remove();
        appendChatBubble('Üzgünüm, bir hata oluştu. Lütfen tekrar dene. 😔', 'ai');
        console.error('Chat error:', error);
    } finally {
        sendBtn.disabled = false;
        input.focus();
    }
}

function appendChatBubble(text, type, timestamp = null) {
    const messagesArea = document.getElementById('chat-messages');
    const bubble = document.createElement('div');
    bubble.className = `chat-bubble chat-bubble-${type}`;

    // Zaman damgası
    const timeStr = timestamp 
        ? new Date(timestamp).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' })
        : new Date().toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' });

    if (type === 'ai') {
        bubble.innerHTML = `
            <div class="chat-avatar">
                <i class="bi bi-robot"></i> Odak AI Koç
                <span class="chat-timestamp">${timeStr}</span>
            </div>
            <div class="chat-content-rendered">${renderMarkdown(text)}</div>
        `;
    } else {
        bubble.innerHTML = `
            <div class="chat-user-text">${escapeHtml(text)}</div>
            <span class="chat-timestamp">${timeStr}</span>
        `;
    }

    messagesArea.appendChild(bubble);
    messagesArea.scrollTop = messagesArea.scrollHeight;
}

function showTypingIndicator() {
    const messagesArea = document.getElementById('chat-messages');
    const typing = document.createElement('div');
    typing.className = 'chat-typing';
    typing.innerHTML = `
        <div class="chat-typing-dot"></div>
        <div class="chat-typing-dot"></div>
        <div class="chat-typing-dot"></div>
    `;
    messagesArea.appendChild(typing);
    messagesArea.scrollTop = messagesArea.scrollHeight;
    return typing;
}

// ─── Basit Markdown Renderer ───
function renderMarkdown(text) {
    if (!text) return '';
    let html = escapeHtml(text);

    // Bold: **text** → <strong>text</strong>
    html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');

    // Italic: *text* → <em>text</em>
    html = html.replace(/\*(.+?)\*/g, '<em>$1</em>');

    // Inline code: `code` → <code>code</code>
    html = html.replace(/`([^`]+)`/g, '<code class="chat-inline-code">$1</code>');

    // Unordered lists: - item → <li>item</li>
    html = html.replace(/^[-•]\s+(.+)$/gm, '<li>$1</li>');
    html = html.replace(/(<li>.*<\/li>\n?)+/g, '<ul class="chat-list">$&</ul>');

    // Numbered lists: 1. item → <li>item</li>
    html = html.replace(/^\d+\.\s+(.+)$/gm, '<li>$1</li>');

    // Line breaks
    html = html.replace(/\n/g, '<br>');

    return html;
}

// ═══════════════════════════════════════
//  AKILLI İÇGÖRÜLER
// ═══════════════════════════════════════
async function loadInsights() {
    try {
        const data = await api.getInsights();
        insightsLoaded = true;

        document.getElementById('insights-loading').classList.add('d-none');
        document.getElementById('insights-content').classList.remove('d-none');

        const container = document.getElementById('insights-cards');
        if (!data.insights || data.insights.length === 0) {
            container.innerHTML = `
                <div class="col-12 text-center py-4">
                    <i class="bi bi-info-circle text-info fs-3 d-block mb-2"></i>
                    <p class="text-secondary small">Henüz yeterli veri yok. Hedef ekle ve görev tamamla!</p>
                </div>
            `;
            return;
        }

        let html = '';
        data.insights.forEach((insight, i) => {
            const typeClass = insight.type || 'motivation';
            html += `
                <div class="col-12 col-md-4">
                    <div class="insight-card insight-card-${typeClass}" style="animation-delay: ${i * 0.1}s;">
                        <div class="d-flex align-items-start gap-3">
                            <div class="insight-icon insight-icon-${typeClass}">
                                ${insight.icon || '💡'}
                            </div>
                            <div>
                                <h6 class="fw-semibold text-white mb-1" style="font-size: 0.9rem;">${escapeHtml(insight.title)}</h6>
                                <p class="text-secondary mb-0" style="font-size: 0.82rem; line-height: 1.5;">${escapeHtml(insight.description)}</p>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        });

        container.innerHTML = html;
    } catch (error) {
        console.error('Insights error:', error);
        document.getElementById('insights-loading').innerHTML = `
            <i class="bi bi-exclamation-circle text-danger d-block mb-2"></i>
            <p class="text-secondary small">İçgörüler yüklenemedi.</p>
        `;
    }
}

// ═══════════════════════════════════════
//  HAFTALIK RAPOR
// ═══════════════════════════════════════
async function loadWeeklyReport() {
    try {
        const report = await api.getWeeklyReport();
        reportLoaded = true;

        document.getElementById('report-loading').classList.add('d-none');
        document.getElementById('report-content').classList.remove('d-none');

        const score = report.score || 0;
        const scorePct = `${score}%`;

        // Score color
        let scoreColor = 'var(--odak-green)';
        if (score < 40) scoreColor = 'var(--odak-red)';
        else if (score < 70) scoreColor = 'var(--odak-amber)';

        let strengthsHtml = '';
        if (report.strengths) {
            report.strengths.forEach(s => {
                strengthsHtml += `<div class="report-strength-item">${escapeHtml(s)}</div>`;
            });
        }

        let improvementsHtml = '';
        if (report.improvements) {
            report.improvements.forEach(s => {
                improvementsHtml += `<div class="report-improve-item">${escapeHtml(s)}</div>`;
            });
        }

        document.getElementById('report-content').innerHTML = `
            <div class="weekly-report-card">
                <div class="weekly-report-header">
                    <div>
                        <h6 class="fw-semibold text-white mb-1">
                            <i class="bi bi-graph-up me-2 text-info"></i>Haftalık Performans Raporu
                        </h6>
                        <small class="text-secondary">Son 7 günlük değerlendirme</small>
                    </div>
                    <div class="weekly-score-circle" style="--score-pct: ${scorePct}; color: ${scoreColor};">
                        ${score}
                    </div>
                </div>
                <div class="weekly-report-body">
                    <!-- Summary -->
                    <p class="text-light mb-4" style="font-size: 0.92rem; line-height: 1.6;">
                        ${escapeHtml(report.summary || '')}
                    </p>

                    <div class="row g-4">
                        <!-- Strengths -->
                        <div class="col-md-6">
                            <h6 class="fw-semibold text-white mb-2" style="font-size: 0.85rem;">
                                <i class="bi bi-check2-circle text-success me-1"></i> Güçlü Yönler
                            </h6>
                            ${strengthsHtml || '<p class="text-secondary small">—</p>'}
                        </div>

                        <!-- Improvements -->
                        <div class="col-md-6">
                            <h6 class="fw-semibold text-white mb-2" style="font-size: 0.85rem;">
                                <i class="bi bi-arrow-up-right text-warning me-1"></i> Gelişim Alanları
                            </h6>
                            ${improvementsHtml || '<p class="text-secondary small">—</p>'}
                        </div>
                    </div>

                    <!-- Tip of the Week -->
                    ${report.tip_of_the_week ? `
                        <div class="report-tip-box">
                            <div class="d-flex align-items-start gap-2">
                                <i class="bi bi-star-fill text-warning mt-1"></i>
                                <div>
                                    <small class="text-uppercase text-secondary fw-medium d-block mb-1" style="letter-spacing:1px; font-size:.65rem;">HAFTANIN TAVSİYESİ</small>
                                    <p class="text-light mb-0 small">${escapeHtml(report.tip_of_the_week)}</p>
                                </div>
                            </div>
                        </div>
                    ` : ''}
                </div>
            </div>
        `;
    } catch (error) {
        console.error('Weekly report error:', error);
        document.getElementById('report-loading').innerHTML = `
            <i class="bi bi-exclamation-circle text-danger d-block mb-2"></i>
            <p class="text-secondary small">Rapor yüklenemedi.</p>
        `;
    }
}

// ═══════════════════════════════════════
//  HEDEF DETAY KARTLARI
// ═══════════════════════════════════════
function renderGoalDetails(goalsAnalysis) {
    const container = document.getElementById('goals-detail-area');
    if (!container || !goalsAnalysis || goalsAnalysis.length === 0) {
        if (container) {
            container.innerHTML = `
                <div class="card odak-glass-card border-0">
                    <div class="card-body p-4 text-center">
                        <i class="bi bi-info-circle text-info fs-3 mb-2 d-block"></i>
                        <p class="text-secondary mb-2">Henüz analiz edilecek hedef yok.</p>
                        <a href="/dashboard" class="btn odak-btn-primary btn-sm px-3">
                            <i class="bi bi-plus-circle me-1"></i> Hedef Oluştur
                        </a>
                    </div>
                </div>
            `;
        }
        return;
    }

    let html = '<h6 class="fw-semibold text-white mb-3"><i class="bi bi-bullseye me-2 text-warning"></i>Hedef Analizi</h6>';

    goalsAnalysis.forEach(goal => {
        const categoryIcons = {
            kariyer: '💼', egitim: '📚', saglik: '🏃',
            kisisel: '🌱', finans: '💰', diger: '📌'
        };
        const icon = categoryIcons[goal.category] || '🎯';

        let progressColor = 'odak-progress-bar';
        let statusText = '';
        if (goal.progress >= 80) {
            progressColor = 'bg-success';
            statusText = '<span class="badge bg-success bg-opacity-25 text-success">Harika!</span>';
        } else if (goal.progress >= 40) {
            progressColor = 'odak-progress-bar';
            statusText = '<span class="badge bg-info bg-opacity-25 text-info">Devam Et</span>';
        } else if (goal.progress > 0) {
            statusText = '<span class="badge bg-warning bg-opacity-25 text-warning">Hızlan</span>';
        } else {
            statusText = '<span class="badge bg-secondary bg-opacity-25 text-secondary">Başla</span>';
        }

        let timeHtml = '';
        const t = goal.time_analysis;
        if (t.has_deadline) {
            const daysColor = t.days_remaining <= 3 ? 'text-danger' : (t.days_remaining <= 7 ? 'text-warning' : 'text-info');
            timeHtml = `
                <div class="d-flex justify-content-between align-items-center mt-2">
                    <small class="text-secondary"><i class="bi bi-clock me-1"></i>Süre: %${Math.round(t.time_passed_pct)} geçti</small>
                    <small class="${daysColor} fw-medium">${t.days_remaining} gün kaldı</small>
                </div>
            `;
        }

        html += `
        <div class="card odak-glass-card border-0 mb-3">
            <div class="card-body p-3">
                <div class="d-flex justify-content-between align-items-start mb-2">
                    <div class="d-flex align-items-center gap-2">
                        <span class="fs-5">${icon}</span>
                        <h6 class="fw-semibold text-white mb-0">${escapeHtml(goal.title)}</h6>
                    </div>
                    ${statusText}
                </div>
                <div class="d-flex justify-content-between align-items-center mb-1">
                    <small class="text-secondary">Görevler: ${goal.completed_tasks}/${goal.total_tasks}</small>
                    <small class="fw-medium text-white">${goal.progress}%</small>
                </div>
                <div class="progress odak-progress" style="height: 6px;">
                    <div class="progress-bar ${progressColor}" style="width: ${goal.progress}%;"></div>
                </div>
                ${timeHtml}
            </div>
        </div>
        `;
    });

    container.innerHTML = html;
}

// ─── Helper ───
function escapeHtml(text) {
    const d = document.createElement('div');
    d.textContent = text;
    return d.innerHTML;
}
