// auth-api.js - API для авторизации пользователей

class AuthAPI {
    constructor() {
        this.baseURL = '/api/users/auth/';
        this.csrfToken = this.getCSRFToken();
    }

    // Получение CSRF токена из мета-тегов
    getCSRFToken() {
        const metaTag = document.querySelector('meta[name="csrf-token"]');
        return metaTag ? metaTag.getAttribute('content') : '';
    }

    // Регистрация пользователя
    async register(userData) {
        try {
            const response = await fetch(`${this.baseURL}register/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.csrfToken,
                },
                body: JSON.stringify(userData),
            });

            const data = await response.json();
            
            if (response.ok) {
                // Сохраняем информацию о пользователе
                this.setUserData(data.user);
                return { success: true, data };
            } else {
                return { success: false, errors: data };
            }
        } catch (error) {
            console.error('Ошибка регистрации:', error);
            return { success: false, error: 'Ошибка соединения с сервером' };
        }
    }

    // Вход пользователя
    async login(email, password) {
        try {
            const response = await fetch(`${this.baseURL}login/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.csrfToken,
                },
                body: JSON.stringify({ email, password }),
            });

            const data = await response.json();
            
            if (response.ok) {
                // Сохраняем информацию о пользователе
                this.setUserData(data.user);
                return { success: true, data };
            } else {
                return { success: false, errors: data };
            }
        } catch (error) {
            console.error('Ошибка входа:', error);
            return { success: false, error: 'Ошибка соединения с сервером' };
        }
    }

    // Выход пользователя
    async logout() {
        try {
            const response = await fetch(`${this.baseURL}logout/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.csrfToken,
                },
            });

            // Очищаем данные пользователя в любом случае
            this.clearUserData();
            
            if (response.ok) {
                return { success: true };
            } else {
                return { success: false, error: 'Ошибка выхода' };
            }
        } catch (error) {
            console.error('Ошибка выхода:', error);
            this.clearUserData(); // Очищаем данные даже при ошибке
            return { success: false, error: 'Ошибка соединения с сервером' };
        }
    }

    // Получение профиля пользователя
    async getProfile() {
        try {
            const response = await fetch('/api/users/users/profile/', {
                method: 'GET',
                headers: {
                    'X-CSRFToken': this.csrfToken,
                },
            });

            if (response.ok) {
                const data = await response.json();
                return { success: true, data };
            } else {
                return { success: false, error: 'Не удалось получить профиль' };
            }
        } catch (error) {
            console.error('Ошибка получения профиля:', error);
            return { success: false, error: 'Ошибка соединения с сервером' };
        }
    }

    // Обновление профиля
    async updateProfile(profileData) {
        try {
            const response = await fetch('/api/users/users/update_profile/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.csrfToken,
                },
                body: JSON.stringify(profileData),
            });

            const data = await response.json();
            
            if (response.ok) {
                this.setUserData(data);
                return { success: true, data };
            } else {
                return { success: false, errors: data };
            }
        } catch (error) {
            console.error('Ошибка обновления профиля:', error);
            return { success: false, error: 'Ошибка соединения с сервером' };
        }
    }

    // Проверка аутентификации
    isAuthenticated() {
        return localStorage.getItem('user_data') !== null;
    }

    // Получение данных пользователя
    getUserData() {
        const userData = localStorage.getItem('user_data');
        return userData ? JSON.parse(userData) : null;
    }

    // Сохранение данных пользователя
    setUserData(userData) {
        localStorage.setItem('user_data', JSON.stringify(userData));
        this.updateUIAuthState(userData);
    }

    // Очистка данных пользователя
    clearUserData() {
        localStorage.removeItem('user_data');
        this.updateUIAuthState(null);
    }

    // Обновление состояния UI в зависимости от аутентификации
    updateUIAuthState(userData) {
        // Обновляем мета-теги
        const authMeta = document.querySelector('meta[name="user-authenticated"]');
        const userMeta = document.querySelector('meta[name="user-data"]');
        
        if (authMeta && userMeta) {
            if (userData) {
                authMeta.setAttribute('content', 'true');
                userMeta.setAttribute('content', JSON.stringify(userData));
            } else {
                authMeta.setAttribute('content', 'false');
                userMeta.setAttribute('content', '{"id": null, "username": "", "email": "", "full_name": ""}');
            }
        }

        // Обновляем элементы интерфейса
        this.updateUIElements(userData);
    }

    // Обновление элементов интерфейса
    updateUIElements(userData) {
        const authLinks = document.querySelectorAll('.auth-link');
        const userMenu = document.querySelector('.user-menu');
        const loginBtn = document.querySelector('.login-btn');
        const logoutBtn = document.querySelector('.logout-btn');

        if (userData) {
            // Пользователь авторизован
            authLinks.forEach(link => {
                if (link.classList.contains('login-link')) {
                    link.style.display = 'none';
                } else if (link.classList.contains('profile-link')) {
                    link.style.display = 'block';
                    link.textContent = userData.full_name || userData.username;
                }
            });

            if (userMenu) {
                userMenu.style.display = 'block';
            }

            if (loginBtn) loginBtn.style.display = 'none';
            if (logoutBtn) logoutBtn.style.display = 'block';
        } else {
            // Пользователь не авторизован
            authLinks.forEach(link => {
                if (link.classList.contains('login-link')) {
                    link.style.display = 'block';
                } else if (link.classList.contains('profile-link')) {
                    link.style.display = 'none';
                }
            });

            if (userMenu) {
                userMenu.style.display = 'none';
            }

            if (loginBtn) loginBtn.style.display = 'block';
            if (logoutBtn) logoutBtn.style.display = 'none';
        }
    }

    // Инициализация событий
    init() {
        // Обработчики кнопок входа/выхода
        const loginBtns = document.querySelectorAll('.login-btn');
        const logoutBtns = document.querySelectorAll('.logout-btn');

        loginBtns.forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.preventDefault();
                window.location.href = '/sign-in/';
            });
        });

        logoutBtns.forEach(btn => {
            btn.addEventListener('click', async (e) => {
                e.preventDefault();
                const result = await this.logout();
                if (result.success) {
                    window.location.reload();
                }
            });
        });

        // Обновляем UI при загрузке страницы
        const userData = this.getUserData();
        this.updateUIAuthState(userData);
    }
}

// Создаем глобальный экземпляр
window.authAPI = new AuthAPI();

// Инициализируем при загрузке DOM
document.addEventListener('DOMContentLoaded', () => {
    window.authAPI.init();
});
