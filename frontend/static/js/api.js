/**
 * Odak - API İletişim Katmanı
 * Backend ile tüm HTTP iletişimini yönetir
 */

const API_BASE = '/api';

class OdakAPI {
    constructor() {
        this.baseUrl = API_BASE;
        this.token = localStorage.getItem('odak_token');
    }

    // ─── Token Yönetimi ───
    setToken(token) {
        this.token = token;
        localStorage.setItem('odak_token', token);
    }

    getToken() {
        return this.token || localStorage.getItem('odak_token');
    }

    clearToken() {
        this.token = null;
        localStorage.removeItem('odak_token');
    }

    isAuthenticated() {
        return !!this.getToken();
    }

    // ─── HTTP İstekleri ───
    async request(endpoint, options = {}) {
        const url = `${this.baseUrl}${endpoint}`;
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers,
        };

        const token = this.getToken();
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        try {
            const response = await fetch(url, { ...options, headers });

            // 204 No Content — boş yanıt (DELETE gibi)
            if (response.status === 204) {
                return null;
            }

            const data = await response.json();

            if (!response.ok) {
                throw {
                    status: response.status,
                    message: data.detail || 'Bir hata oluştu.',
                    data,
                };
            }
            return data;
        } catch (error) {
            if (error.status) throw error;
            throw {
                status: 0,
                message: 'Sunucuya bağlanılamıyor. Lütfen bağlantınızı kontrol edin.',
            };
        }
    }

    async get(endpoint) {
        return this.request(endpoint, { method: 'GET' });
    }

    async post(endpoint, body) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(body),
        });
    }

    async put(endpoint, body) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(body),
        });
    }

    async delete(endpoint) {
        return this.request(endpoint, { method: 'DELETE' });
    }

    // ─── Auth API ───
    async register(email, username, password) {
        return this.post('/auth/register', { email, username, password });
    }

    async login(email, password) {
        const data = await this.post('/auth/login', { email, password });
        if (data.access_token) {
            this.setToken(data.access_token);
        }
        return data;
    }

    async getMe() {
        return this.get('/auth/me');
    }

    logout() {
        this.clearToken();
        window.location.href = '/';
    }

    // ─── Goals API ───
    async getGoals() { return this.get('/goals'); }
    async createGoal(data) { return this.post('/goals', data); }
    async updateGoal(id, data) { return this.put(`/goals/${id}`, data); }
    async deleteGoal(id) { return this.delete(`/goals/${id}`); }

    // ─── Tasks API ───
    async getTasks(goalId) { return this.get(`/goals/${goalId}/tasks`); }
    async createTask(goalId, data) { return this.post(`/goals/${goalId}/tasks`, data); }
    async updateTask(id, data) { return this.put(`/tasks/${id}`, data); }
    async deleteTask(id) { return this.delete(`/tasks/${id}`); }

    // ─── Coach API ───
    async getTodayPlan() { return this.get('/coach/today'); }
    async getTaskQuiz(taskId) { return this.get(`/coach/quiz/task/${taskId}`); }
    async getGoalFinalQuiz(goalId) { return this.get(`/coach/quiz/goal/${goalId}`); }
    async sendChatMessage(message) { return this.post('/coach/chat', { message }); }
    async getChatHistory() { return this.get('/coach/chat/history'); }
    async clearChatHistory() { return this.delete('/coach/chat/clear'); }
    async getWeeklyReport() { return this.get('/coach/weekly-report'); }
    async getInsights() { return this.get('/coach/insights'); }
    async getAchievements() { return this.get('/coach/achievements'); }

    // ─── Task Notes API ───
    async updateTaskNotes(taskId, notes) { return this.put(`/tasks/${taskId}`, { notes }); }
}

// Global API instance
const api = new OdakAPI();
