/**
 * Odak - Auth İşlemleri
 * Bootstrap 5 form validation ile giriş ve kayıt
 */

document.addEventListener('DOMContentLoaded', () => {
    // Zaten giriş yapmışsa dashboard'a yönlendir
    if (api.isAuthenticated()) {
        window.location.href = '/dashboard';
        return;
    }

    // ─── Login Form ───
    setupFormValidation('login-form', async () => {
        const email = document.getElementById('login-email').value.trim();
        const password = document.getElementById('login-password').value;

        if (!email || !password) {
            showToast('Lütfen tüm alanları doldurun.', 'warning');
            return;
        }

        setButtonLoading('login-btn', true);

        try {
            await api.login(email, password);
            showToast('Giriş başarılı! Yönlendiriliyorsunuz...', 'success');

            setTimeout(() => {
                window.location.href = '/dashboard';
            }, 800);
        } catch (error) {
            showToast(error.message || 'E-posta veya şifre hatalı.', 'error');
        } finally {
            setButtonLoading('login-btn', false);
        }
    });

    // ─── Register Form ───
    setupFormValidation('register-form', async () => {
        const username = document.getElementById('register-username').value.trim();
        const email = document.getElementById('register-email').value.trim();
        const password = document.getElementById('register-password').value;

        if (!username || !email || !password) {
            showToast('Lütfen tüm alanları doldurun.', 'warning');
            return;
        }

        if (password.length < 6) {
            showToast('Şifre en az 6 karakter olmalıdır.', 'warning');
            return;
        }

        setButtonLoading('register-btn', true);

        try {
            await api.register(email, username, password);
            showToast('Hesabınız oluşturuldu! Şimdi giriş yapabilirsiniz.', 'success', 5000);

            // Giriş sekmesine geç
            setTimeout(() => {
                const loginTab = document.getElementById('login-tab');
                if (loginTab) {
                    const tab = new bootstrap.Tab(loginTab);
                    tab.show();
                }
                document.getElementById('login-email').value = email;

                // Register formunu sıfırla
                const regForm = document.getElementById('register-form');
                regForm.reset();
                regForm.classList.remove('was-validated');
            }, 1200);
        } catch (error) {
            showToast(error.message || 'Kayıt başarısız. Lütfen tekrar deneyin.', 'error');
        } finally {
            setButtonLoading('register-btn', false);
        }
    });
});
