// API методы для работы с каталогом товаров
class CatalogAPI {
    constructor() {
        // Инициализируем счетчик корзины при создании экземпляра
        this.updateCartCounter();
    }

    // Получение списка категорий
    async getCategories() {
        return window.api.get('products/categories/');
    }

    // Получение списка товаров с фильтрацией
    async getProducts(filters = {}) {
        const params = new URLSearchParams();

        if (filters.category) params.append('category', filters.category);
        if (filters.search) params.append('search', filters.search);
        if (filters.min_price) params.append('min_price', filters.min_price);
        if (filters.max_price) params.append('max_price', filters.max_price);
        if (filters.manufacturer) params.append('manufacturer', filters.manufacturer);
        if (filters.attributes) {
            filters.attributes.forEach(attr => {
                params.append('attributes', attr);
            });
        }
        if (filters.ordering) params.append('ordering', filters.ordering);
        if (filters.page) params.append('page', filters.page);
        if (filters.page_size) params.append('page_size', filters.page_size);

        return window.api.get(`products/products/?${params.toString()}`);
    }

    // Получение детальной информации о товаре
    async getProduct(slug) {
        return window.api.get(`products/products/${slug}/`);
    }

    // Получение товара по ID для корзины (ИСПРАВЛЕНО: использует правильный endpoint)
    async getProductById(productId, httpClient = axios) {
        const response = await httpClient.get(`/api/products-by-id/${productId}/`);
        return response.data;
    }

    // Получение отзывов о товаре
    async getProductReviews(productId) {
        return window.api.get(`reviews/?product=${productId}`);
    }

    // Добавление отзыва
    async addReview(productId, rating, text) {
        return window.api.post('reviews/create_review/', {
            product_id: productId,
            rating: rating,
            text: text,
        });
    }

    // Добавление товара в корзину (ИЗМЕНЕНО: работа с ID)
    addToCart(productId, quantity = 1) {
        // Локальное хранение корзины
        let cart = this.getCart();
        const existingItem = cart.find(item => item.id === productId);

        if (existingItem) {
            existingItem.quantity += quantity;
        } else {
            cart.push({
                id: productId,           // ← изменение: id вместо slug
                quantity: quantity,
                added_at: new Date().toISOString(),
            });
        }

        this.saveCart(cart);
        return {success: true, cart: cart};
    }

    // Работа с корзиной (локальное хранение)
    getCart() {
        const cart = localStorage.getItem('cart');
        return cart ? JSON.parse(cart) : [];
    }

    saveCart(cart) {
        localStorage.setItem('cart', JSON.stringify(cart));
        this.updateCartCounter();
    }

    // Удаление товара из корзины (ИЗМЕНЕНО: id вместо slug)
    removeFromCart(productId) {
        let cart = this.getCart();
        cart = cart.filter(item => item.id !== productId);
        this.saveCart(cart);
    }

    // Обновление количества товара (ИЗМЕНЕНО: id вместо slug)
    updateCartQuantity(productId, quantity) {
        let cart = this.getCart();
        const item = cart.find(item => item.id === productId);
        if (item) {
            item.quantity = quantity;
            this.saveCart(cart);
        }
    }

    clearCart() {
        localStorage.removeItem('cart');
        this.updateCartCounter();
    }

    // Синхронизация данных корзины с сервером (НОВЫЙ МЕТОД)
    syncCartData(products) {
        const cart = this.getCart();
        products.forEach(serverProduct => {
            const cartItem = cart.find(item => item.id === serverProduct.id);
            if (cartItem) {
                cartItem.title = serverProduct.name;
                cartItem.price = serverProduct.price;
                cartItem.images = serverProduct.images;
            }
        });
        this.saveCart(cart);
    }

    // Исправленный селектор счетчика
    updateCartCounter() {
        const cart = this.getCart();
        const totalItems = cart.reduce((sum, item) => sum + item.quantity, 0);

        // ИСПРАВЛЕНИЕ: используем ID селектор
        const counter = document.querySelector('#cart-counter');
        if (counter) {
            counter.textContent = totalItems;
            counter.style.display = totalItems > 0 ? 'inline' : 'none';
        }

        // ДОБАВЛЯЕМ: Обновляем сумму "Итого" в корзине
        const totalElements = document.querySelectorAll('.Cart-block_total .Cart-price');
        if (totalElements.length > 0) {
            const totalPrice = cart.reduce((sum, item) => sum + (item.price * item.quantity), 0);
            totalElements.forEach(element => {
                element.textContent = `$${totalPrice.toFixed(2)}`;
            });
        }

        // Обновляем сумму корзины в хедере
        const cartPriceElement = document.querySelector('#cart-price');
        if (cartPriceElement) {
            const totalPrice = cart.reduce((sum, item) => sum + (item.price * item.quantity), 0);
            cartPriceElement.textContent = `$${totalPrice.toFixed(2)}`;
        }

    }
}

// Глобальный экземпляр каталога API
window.catalogAPI = new CatalogAPI();
