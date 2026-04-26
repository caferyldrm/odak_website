/**
 * Odak - Dashboard İşlemleri
 * Hedef oluşturma, listeleme, görev yönetimi ve istatistikler
 */

let currentUser = null;
let currentGoals = [];

document.addEventListener('DOMContentLoaded', () => {
    if (!api.isAuthenticated()) {
        window.location.href = '/';
        return;
    }
    loadDashboard();
    setupGoalForm();
});

// ─── Dashboard Yükleme ───
async function loadDashboard() {
    try {
        currentUser = await loadNavbarUser();
        if (!currentUser) return;

        const welcomeName = document.getElementById('welcome-name');
        if (welcomeName) welcomeName.textContent = currentUser.username;

        // Hedefleri yükle
        await loadGoals();
        
        // Bugünün Planı (Yapay Zeka Destekli) yükle
        await loadTodayPlan();

        // İstatistikleri güncelle
        updateStats();

    } catch (error) {
        console.error('Dashboard yüklenemedi:', error);
        showToast('Veriler yüklenirken bir hata oluştu.', 'error');
    }
}

// ─── Hedef Oluşturma Formu ───
function setupGoalForm() {
    const saveBtn = document.getElementById('btn-save-goal');
    if (!saveBtn) return;

    saveBtn.addEventListener('click', async () => {
        const title = document.getElementById('goal-title').value.trim();
        const description = document.getElementById('goal-description').value.trim();
        const category = document.getElementById('goal-category').value;
        const targetDate = document.getElementById('goal-target-date').value;

        // Validation
        const form = document.getElementById('goal-form');
        if (!title) {
            form.classList.add('was-validated');
            return;
        }

        saveBtn.disabled = true;
        saveBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Oluşturuluyor...';

        try {
            const goalData = { title };
            if (description) goalData.description = description;
            if (category) goalData.category = category;
            if (targetDate) goalData.target_date = targetDate;

            await api.createGoal(goalData);

            // Modal kapat
            const modal = bootstrap.Modal.getInstance(document.getElementById('goalModal'));
            if (modal) modal.hide();

            // Formu sıfırla
            form.reset();
            form.classList.remove('was-validated');

            showToast('🎯 Hedef başarıyla oluşturuldu!', 'success');

            // Hedefleri yeniden yükle
            await loadGoals();
            await refreshUser();
            updateStats();

        } catch (error) {
            showToast(error.message || 'Hedef oluşturulamadı.', 'error');
        } finally {
            saveBtn.disabled = false;
            saveBtn.innerHTML = '<i class="bi bi-check-lg me-1"></i> Oluştur';
        }
    });
}

// ─── Kullanıcı Bilgisini Yenile ───
async function refreshUser() {
    try {
        currentUser = await api.getMe();
        // Navbar güncelle
        setInner('nav-streak-val', currentUser.streak);
        setInner('nav-level-val', currentUser.level);
    } catch (e) { /* sessiz */ }
}

// ─── Hedefleri Yükle ve Göster ───
async function loadGoals() {
    try {
        currentGoals = await api.getGoals();
        renderGoals(currentGoals);
    } catch (error) {
        console.error('Hedefler yüklenemedi:', error);
    }
}

// ─── Hedefleri Render Et ───
function renderGoals(goals) {
    const goalsArea = document.getElementById('goals-area');
    if (!goalsArea) return;

    if (!goals || goals.length === 0) {
        // Boş durum
        goalsArea.innerHTML = `
            <div class="card-body p-5 text-center">
                <div class="odak-empty-icon mx-auto mb-3">
                    <i class="bi bi-plus-lg fs-2"></i>
                </div>
                <h4 class="fw-semibold text-white mb-2">Hedef belirlemeye hazır mısın?</h4>
                <p class="text-secondary mb-4 mx-auto" style="max-width: 380px;">
                    İlk hedefini oluştur ve başarıya giden yolda ilk adımını at.
                </p>
                <button class="btn odak-btn-primary px-4 py-2 fw-semibold"
                        data-bs-toggle="modal" data-bs-target="#goalModal">
                    <i class="bi bi-plus-circle me-1"></i> İlk Hedefini Oluştur
                </button>
            </div>
        `;
        return;
    }

    // Hedef kartlarını render et
    let html = `<div class="card-body p-4">
        <div class="d-flex justify-content-between align-items-center mb-4">
            <h5 class="fw-semibold text-white mb-0">
                <i class="bi bi-lightning-charge me-2 text-warning"></i>Hedeflerim
            </h5>
            <button class="btn odak-btn-primary btn-sm px-3"
                    data-bs-toggle="modal" data-bs-target="#goalModal">
                <i class="bi bi-plus-lg me-1"></i> Yeni Hedef
            </button>
        </div>
        <div class="row g-3">`;

    goals.forEach(goal => {
        const categoryIcons = {
            kariyer: '💼', egitim: '📚', saglik: '🏃',
            kisisel: '🌱', finans: '💰', diger: '📌'
        };
        const icon = categoryIcons[goal.category] || '🎯';
        const statusBadge = goal.status === 'completed'
            ? '<span class="badge bg-success bg-opacity-25 text-success">Tamamlandı</span>'
            : '<span class="badge bg-primary bg-opacity-25 text-primary-emphasis">Aktif</span>';

        html += `
        <div class="col-12 col-md-6">
            <div class="card odak-glass-card border-0 h-100 goal-card" data-goal-id="${goal.id}" style="cursor:pointer;">
                <div class="card-body p-3">
                    <div class="d-flex justify-content-between align-items-start mb-2">
                        <div class="d-flex align-items-center gap-2">
                            <span class="fs-5">${icon}</span>
                            <h6 class="fw-semibold text-white mb-0">${escapeHtml(goal.title)}</h6>
                        </div>
                        <div class="d-flex align-items-center gap-2">
                            ${statusBadge}
                            <button class="btn btn-sm btn-outline-danger border-0 p-1 btn-delete-goal"
                                    data-goal-id="${goal.id}" title="Sil">
                                <i class="bi bi-trash3"></i>
                            </button>
                        </div>
                    </div>
                    ${goal.description ? `<p class="text-secondary small mb-2">${escapeHtml(goal.description)}</p>` : ''}
                    <div class="progress odak-progress mb-2" style="height: 6px;">
                        <div class="progress-bar odak-progress-bar" style="width: ${goal.progress}%;"
                             role="progressbar" aria-valuenow="${goal.progress}"></div>
                    </div>
                    <div class="d-flex justify-content-between align-items-center">
                        <small class="text-secondary">İlerleme: <span class="text-white fw-medium">${goal.progress}%</span></small>
                        ${goal.target_date ? `<small class="text-secondary"><i class="bi bi-calendar3 me-1"></i>${goal.target_date}</small>` : ''}
                    </div>
                    <!-- Görev listesi (toggle ile açılır) -->
                    <div class="goal-tasks mt-3 d-none" id="tasks-${goal.id}">
                        <hr class="border-secondary-subtle my-2">
                        <div class="d-flex justify-content-between align-items-center mb-2">
                            <small class="text-uppercase text-secondary fw-medium" style="letter-spacing:1px; font-size:.7rem;">Görevler</small>
                        </div>
                        <div id="task-list-${goal.id}" class="task-list">
                            <div class="text-center py-2">
                                <span class="spinner-border spinner-border-sm text-secondary"></span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>`;
    });

    html += '</div></div>';
    goalsArea.innerHTML = html;

    // ─── Event Delegation: Kart Tıklama (görevleri aç/kapat) ───
    goalsArea.querySelectorAll('.goal-card').forEach(card => {
        card.addEventListener('click', (e) => {
            // Eğer silme butonuna veya checkbox'a tıklandıysa kart toggle yapma
            if (e.target.closest('.btn-delete-goal') || e.target.closest('.form-check-input') || e.target.closest('label')) {
                return;
            }
            const goalId = card.dataset.goalId;
            if (goalId) toggleGoalTasks(parseInt(goalId));
        });
    });

    // ─── Event Delegation: Silme Butonları ───
    goalsArea.querySelectorAll('.btn-delete-goal').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            e.preventDefault();
            const goalId = parseInt(btn.dataset.goalId);
            deleteGoal(goalId);
        });
    });
}

// ─── Görevleri Aç/Kapat ───
async function toggleGoalTasks(goalId) {
    const tasksDiv = document.getElementById(`tasks-${goalId}`);
    if (!tasksDiv) return;

    if (tasksDiv.classList.contains('d-none')) {
        tasksDiv.classList.remove('d-none');
        await loadTasks(goalId);
    } else {
        tasksDiv.classList.add('d-none');
    }
}

// ─── Görevleri Yükle ───
async function loadTasks(goalId) {
    const taskList = document.getElementById(`task-list-${goalId}`);
    if (!taskList) return;

    try {
        const tasks = await api.getTasks(goalId);
        renderTasks(taskList, tasks, goalId);
    } catch (error) {
        taskList.innerHTML = '<small class="text-danger">Görevler yüklenemedi.</small>';
    }
}

// ─── Görevleri Render Et ───
function renderTasks(container, tasks, goalId) {
    if (!tasks || tasks.length === 0) {
        container.innerHTML = '<small class="text-secondary">Henüz görev yok.</small>';
        return;
    }

    const priorityColors = { 1: 'secondary', 2: 'info', 3: 'warning', 4: 'danger' };

    let html = '';
    tasks.forEach(task => {
        const checked = task.is_completed ? 'checked' : '';
        const lineThrough = task.is_completed ? 'text-decoration-line-through text-secondary' : 'text-light';
        const pColor = priorityColors[task.priority] || 'secondary';

        html += `
        <div class="d-flex align-items-center gap-2 py-1 task-item" id="task-item-${task.id}">
            <div class="form-check mb-0">
                <input class="form-check-input" type="checkbox" ${checked}
                       onchange="handleTaskToggleRequest(${task.id}, ${goalId}, 'check-${task.id}')" id="check-${task.id}"
                       style="cursor:pointer;" ${checked === 'checked' ? '' : `data-task-title="${escapeHtml(task.title)}"`}>
            </div>
            <label for="check-${task.id}" class="small ${lineThrough} flex-grow-1 mb-0" style="cursor:pointer;">
                ${escapeHtml(task.title)}
            </label>
            <span class="badge bg-${pColor} bg-opacity-25 text-${pColor}" style="font-size:.6rem;">
                P${task.priority}
            </span>
        </div>`;
    });

    container.innerHTML = html;
}

// ─── Görev Toggle Yürütme (API İşlemi) ───
async function executeTaskToggle(taskId, goalId) {
    try {
        const task = await api.post(`/tasks/${taskId}/toggle`, {});

        if (task.is_completed) {
            showToast('✅ Görev tamamlandı! +10 XP', 'success');
        } else {
            showToast('↩️ Görev geri alındı.', 'info');
        }

        // Görevleri ve hedefleri yeniden yükle
        await loadTasks(goalId);
        await loadGoals();
        await loadTodayPlan();
        await refreshUser();
        updateStats();

    } catch (error) {
        showToast(error.detail || 'Görev güncellenirken hata oluştu (Öncekileri tamamlamamış olabilirsiniz).', 'error');
        // Hatada checkbox'ı eski haline çevirmemiz lazım
        const cb1 = document.getElementById(`check-${taskId}`);
        const cb2 = document.getElementById(`today-task-${taskId}`);
        if(cb1) cb1.checked = !cb1.checked;
        if(cb2) cb2.checked = !cb2.checked;
    }
}

// ─── Hedef Sil ───
async function deleteGoal(goalId) {
    showConfirmModal(
        'Hedefi Sil',
        'Bu hedef ve tüm alt görevleri kalıcı olarak silinecek. Devam etmek istiyor musunuz?',
        async () => {
            try {
                await api.deleteGoal(goalId);
                showToast('🗑️ Hedef silindi.', 'info');
                await loadGoals();
                await refreshUser();
                updateStats();
            } catch (error) {
                showToast('Hedef silinemedi.', 'error');
            }
        }
    );
}

// ─── İstatistikleri Güncelle ───
function updateStats() {
    const activeGoals = currentGoals.filter(g => g.status === 'active').length;
    setInner('stat-goals', activeGoals);
    setInner('stat-completed', currentUser?.total_completed_tasks || 0);
    setInner('stat-xp', (currentUser?.xp || 0).toLocaleString('tr-TR'));
    setInner('stat-streak', `${currentUser?.streak || 0}`);

    // XP Progress Bar
    if (currentUser) {
        const xpForLevel = currentUser.level * 100;
        const xpInLevel = currentUser.xp % xpForLevel;
        const xpProgress = Math.min((xpInLevel / xpForLevel) * 100, 100);
        setInner('xp-level', currentUser.level);
        setInner('xp-current', xpInLevel);
        setInner('xp-needed', xpForLevel);
        const bar = document.getElementById('xp-progress-bar');
        if (bar) {
            bar.style.width = `${xpProgress}%`;
            bar.setAttribute('aria-valuenow', xpProgress);
        }
    }
}

// ─── Helpers ───
function setInner(id, val) {
    const el = document.getElementById(id);
    if (el) el.textContent = val;
}

function escapeHtml(text) {
    const d = document.createElement('div');
    d.textContent = text;
    return d.innerHTML;
}
// ─── Bugünün Planını Yükle (AI Destekli) ───
async function loadTodayPlan() {
    const area = document.getElementById('today-plan-area');
    if (!area) return;

    try {
        const todayData = await api.getTodayPlan();
        if (!todayData.has_plan || !todayData.plans || todayData.plans.length === 0) {
            area.innerHTML = ''; // Plan yoksa alanı temizle
            return;
        }

        let html = '<h5 class="fw-semibold text-white mb-3" style="font-size: 1.1rem;"><i class="bi bi-robot text-info me-2"></i>Bugünün AI Odak Planı</h5><div class="row g-3">';
        
        todayData.plans.forEach(plan => {
            html += `
            <div class="col-12 col-lg-6">
                <div class="card odak-glass-card border-0 border-start border-info border-4 h-100">
                    <div class="card-body p-3">
                        <div class="d-flex justify-content-between align-items-center mb-2">
                            <span class="badge bg-info bg-opacity-25 text-info">${escapeHtml(plan.goal_title)}</span>
                            <small class="text-info fw-medium">Gün ${plan.day_number}</small>
                        </div>
                        <p class="text-light mb-3" style="font-size: 0.9rem; line-height: 1.4;">
                            <i class="bi bi-chat-left-quote text-secondary me-1"></i>
                            ${escapeHtml(plan.daily_advice)}
                        </p>
                        <div class="d-flex align-items-center bg-dark bg-opacity-50 p-2 rounded">
                            <div class="form-check mb-0">
                                <input class="form-check-input border-secondary" type="checkbox" id="today-task-${plan.next_task.id}"
                                       onchange="handleTaskToggleRequest(${plan.next_task.id}, ${plan.goal_id}, 'today-task-${plan.next_task.id}')" style="cursor:pointer;" 
                                       data-task-title="${escapeHtml(plan.next_task.title)}">
                                <label class="form-check-label ms-2 fw-medium text-white" for="today-task-${plan.next_task.id}" style="cursor:pointer;">
                                    ${escapeHtml(plan.next_task.title)}
                                </label>
                            </div>
                        </div>
                    </div>
                </div>
            </div>`;
        });
        
        html += '</div>';
        area.innerHTML = html;
    } catch (e) {
        console.error("Bugünün planı yüklenemedi", e);
    }
}

// ─── Quiz & Task Wrapper Engine ───
window.quizState = {
    taskId: null,
    goalId: null,
    questions: [],
    checkboxId: null
};

let quizModalInstance = null;

async function handleTaskToggleRequest(taskId, goalId, checkboxId) {
    const cb = document.getElementById(checkboxId);
    if (!cb) return;
    
    // Eğer görev *geri alınıyorsa (is_completed false olacaksa)* direkt çalıştır (Quizsiz)
    if (!cb.checked) {
        executeTaskToggle(taskId, goalId);
        return;
    }
    
    // Görev TİKLENDİ 
    // Checkbox'ı geri al (modal'dan geçecek)
    cb.checked = false;

    // Sınav UI hazırlığı
    window.quizState.taskId = taskId;
    window.quizState.goalId = goalId;
    window.quizState.checkboxId = checkboxId;

    if (!quizModalInstance) {
        quizModalInstance = new bootstrap.Modal(document.getElementById('quizModal'), { keyboard: false });
    }
    
    document.getElementById('quiz-loading').style.display = 'block';
    document.getElementById('quiz-content').style.display = 'none';
    document.getElementById('quiz-footer').style.display = 'none';
    quizModalInstance.show();

    try {
        // On-demand: Tek istek ile AI quiz üret (backend anında üretir)
        const res = await api.getTaskQuiz(taskId);
        
        if (res && res.status === "ready" && res.quiz && Array.isArray(res.quiz)) {
            window.quizState.questions = res.quiz;
            renderQuizQuestions(res.quiz);
            return;
        }
        
        // Quiz varsa ama status yoksa (geriye dönük uyumluluk)
        if (res && res.quiz && Array.isArray(res.quiz)) {
            window.quizState.questions = res.quiz;
            renderQuizQuestions(res.quiz);
            return;
        }
        
        throw new Error("Sunucudan gelen sınav formatı hatalı.");
    } catch(e) {
        document.getElementById('quiz-loading').style.display = 'none';
        const content = document.getElementById('quiz-content');
        content.style.display = 'block';
        
        let errMsg = e.detail || e.message || (typeof e === 'object' ? JSON.stringify(e) : e.toString());
        
        content.innerHTML = `
            <div class="alert alert-warning text-dark">
                <i class="bi bi-exclamation-triangle-fill me-2"></i>
                <strong>Sınav Yüklenemedi!</strong><br><br>
                Sınav soruları oluşturulurken bir problem yaşandı: <em>${escapeHtml(errMsg)}</em>
            </div>
        `;
        document.getElementById('quiz-footer').style.display = 'block';
        document.getElementById('btn-submit-quiz').textContent = "Kapat ve Tekrar Dene";
        document.getElementById('btn-submit-quiz').className = "btn btn-secondary px-4 w-100";
        
        const btn = document.getElementById('btn-submit-quiz');
        btn.replaceWith(btn.cloneNode(true)); // event listener temizle
        document.getElementById('btn-submit-quiz').addEventListener('click', () => {
            quizModalInstance.hide();
            // Görev tamamlanmadan kalır
        });
    }
}

function renderQuizQuestions(quizArray) {
    document.getElementById('quiz-loading').style.display = 'none';
    const content = document.getElementById('quiz-content');
    content.style.display = 'block';
    
    // Normal durum için Buton metni + event attach geri alıyoruz (hata durumunda silindiği için global attach buraya tasınıyor)
    const btn = document.getElementById('btn-submit-quiz');
    btn.textContent = "Önizlemeyi Bitir ve Sınavı Tamamla";
    btn.replaceWith(btn.cloneNode(true)); // reset listeners
    document.getElementById('btn-submit-quiz').addEventListener('click', handleQuizSubmit);
    
    let html = '';
    quizArray.forEach((q, index) => {
        const questionText = q.question || q.soru || "Bu görev ile hedefinize ne kadar yaklaştınız?";
        let opts = q.options || q.secenekler || ["Çok yaklaştım", "Biraz", "Emin değilim", "Fikrim yok"];
        if (!Array.isArray(opts)) opts = ["A", "B", "C", "D"];
        
        // Correct index'i koru ki form submit olurken patlamasın (0 olarak ata)
        q.correct_index = q.correct_index !== undefined ? q.correct_index : 0;
        
        html += `
        <div class="mb-4 quiz-question-block bg-dark bg-opacity-25 p-3 rounded border border-secondary-subtle">
            <p class="fw-semibold mb-3">${index + 1}. ${escapeHtml(questionText)}</p>
            <div class="d-flex flex-column gap-2 ps-2">
        `;
        opts.forEach((opt, optIndex) => {
            html += `
                <div class="form-check custom-radio-odak">
                    <input class="form-check-input" type="radio" name="quiz-q-${index}" id="quiz-q-${index}-opt-${optIndex}" value="${optIndex}">
                    <label class="form-check-label text-light opacity-75" id="label-q-${index}-opt-${optIndex}" for="quiz-q-${index}-opt-${optIndex}">${escapeHtml(opt)}</label>
                </div>
            `;
        });
        
        const explanationText = q.explanation || "Açıklama yapay zeka tarafından sağlanmadı.";
        html += `   </div>
            <div class="mt-3 p-2 bg-info bg-opacity-10 border border-info rounded text-info small d-none" id="q-exp-${index}">
                <i class="bi bi-info-circle-fill me-1"></i> <strong>Cevap Açıklaması:</strong> <span>${escapeHtml(explanationText)}</span>
            </div>
        </div>`;
    });
    content.innerHTML = html;
    document.getElementById('quiz-footer').style.display = 'block';
}

function handleQuizSubmit() {
    const qs = window.quizState.questions || [];
    let correctCount = 0;
    
    // Şıkları değerlendir ve renkleri uygula
    qs.forEach((q, index) => {
        const selectedInput = document.querySelector(`input[name="quiz-q-${index}"]:checked`);
        const selectedValue = selectedInput ? parseInt(selectedInput.value) : -1;
        
        // Form öğelerini kilitle
        document.querySelectorAll(`input[name="quiz-q-${index}"]`).forEach(inp => inp.disabled = true);
        
        if (selectedValue === q.correct_index) {
            correctCount++;
        } else {
            // Kullanıcı yanlış bir şık seçtiyse veya boş bıraktıysa 
            if (selectedValue !== -1) {
                const wrongLabel = document.getElementById(`label-q-${index}-opt-${selectedValue}`);
                if (wrongLabel) {
                    wrongLabel.classList.remove('text-light', 'opacity-75');
                    wrongLabel.classList.add('text-danger', 'text-decoration-line-through');
                }
            }
            // Yanlış sorularda açıklama barını (Gemini'den gelen explanation) göster
            const expDiv = document.getElementById(`q-exp-${index}`);
            if (expDiv) expDiv.classList.remove('d-none');
        }
        
        // Her zaman Doğru Şıkkı Yeşile Boya
        const correctLabel = document.getElementById(`label-q-${index}-opt-${q.correct_index}`);
        if(correctLabel) {
            correctLabel.classList.remove('text-light', 'opacity-75');
            correctLabel.classList.add('text-success', 'fw-bold');
            correctLabel.innerHTML = `<i class="bi bi-check-circle-fill me-1"></i> ` + correctLabel.innerHTML;
        }
    });

    const successThreshold = Math.ceil(qs.length / 2); // En az yarısından fazlası (%60 - 3/5 doğru)

    const btn = document.getElementById('btn-submit-quiz');
    btn.replaceWith(btn.cloneNode(true)); // Event listener temizliği
    const newBtn = document.getElementById('btn-submit-quiz');

    if (correctCount >= successThreshold || qs.length === 0) {
        newBtn.innerHTML = `Tebrikler! (${correctCount}/${qs.length} Doğru) <strong>Görevi Tamamla</strong>`;
        newBtn.className = 'btn btn-success px-4 w-100';
        
        newBtn.addEventListener('click', () => {
            showToast('🎉 Harika! Sınavı tamamladın.', 'success');
            quizModalInstance.hide();
            
            const cb = document.getElementById(window.quizState.checkboxId);
            if (cb) cb.checked = true;
            executeTaskToggle(window.quizState.taskId, window.quizState.goalId);
        });
    } else {
        newBtn.innerHTML = `Sınavı Geçemediniz (${correctCount}/${qs.length} Doğru). Kapat ve Tekrar Dene`;
        newBtn.className = 'btn btn-danger px-4 w-100';
        
        newBtn.addEventListener('click', () => {
            showToast('Daha çok pratik yapıp sonra tekrar denemelisin.', 'warning');
            quizModalInstance.hide();
        });
    }
}
