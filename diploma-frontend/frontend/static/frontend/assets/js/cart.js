var mix = {
    methods: {
        // Обогащение данных корзины для отображения
        enrichCartData(rawCart) {
            return rawCart.map(item => ({
                ...item,
                name: item.name || `Product ${item.id}`,
                images: item.images || [{src: "/static/frontend/assets/img/logo.png"}],
                price: item.price || 0
            }));
        },

        async updateCartFromServer(rawCart) {
            const productIds = rawCart.map(item => item.id);
            try {
                const products = await Promise.all(
                    productIds.map(id => {
                        return axios.get(`/api/products-by-id/${id}/`).then(response => response.data);
                    })
                );

                // Обновляем данные с сервера
                const updatedCart = rawCart.map(item => {
                    const serverProduct = products.find(p => p.id === item.id);
                    return serverProduct ? {
                        ...item,
                        name: serverProduct.name,
                        price: serverProduct.price,
                        images: serverProduct.images
                    } : item;
                });

                // Сохраняем обновленные данные
                localStorage.setItem('cart', JSON.stringify(updatedCart));
                console.log('Данные корзины обновлены с сервера:', updatedCart);


                // // Обновить основной Vue instance если найден
                // if (document.querySelector('#site').__vue__) {
                //     document.querySelector('#site').__vue__.cartItems = vueContext.cartItems;
                // }
            } catch (error) {
                console.warn('Не удалось обновить данные с сервера');
            }
        },


        addToBasket(productId) {
            // Сохранить правильный контекст Vue
            const vueContext = this;

            if (window.catalogAPI) {
                window.catalogAPI.addToCart(productId, 1);
                const updatedCart = window.catalogAPI.getCart();
                // Исправить: использовать сохраненный контекст
                vueContext.cartItems = vueContext.enrichCartData(updatedCart);
                if (window.catalogAPI.updateCartCounter) {
                    window.catalogAPI.updateCartCounter();
                }
            } else {
                // Fallback на прямое чтение localStorage
                const cart = localStorage.getItem('cart');
                const rawCart = cart ? JSON.parse(cart) : [];
                const existingItem = rawCart.find(item => item.id === productId);
                if (existingItem) {
                    existingItem.quantity += 1;
                } else {
                    rawCart.push({
                        id: productId,
                        quantity: 1,
                        added_at: new Date().toISOString(),
                    });
                }
                localStorage.setItem('cart', JSON.stringify(rawCart));
            }
        },
        removeFromBasket(productId, count) {
            // Сохранить правильный контекст Vue
            const vueContext = this;

            if (window.catalogAPI) {
                if (count === 'all') {
                    window.catalogAPI.removeFromCart(productId);
                } else {
                    // Исправление: работать напрямую с localStorage
                    const cart = window.catalogAPI.getCart();
                    const item = cart.find(item => item.id === productId);
                    if (item) {
                        if (count === 'all' || item.quantity <= count) {
                            window.catalogAPI.removeFromCart(productId);  // Удалить товар полностью
                        } else {
                            item.quantity -= count;  // Уменьшить количество
                            window.catalogAPI.saveCart(cart);  // Сохранить изменения
                        }
                    }
                }

                // Обновить Vue данные
                const updatedCart = window.catalogAPI.getCart();
                vueContext.cartItems = vueContext.enrichCartData(updatedCart);
                if (window.catalogAPI.updateCartCounter) {
                    window.catalogAPI.updateCartCounter();
                }
            } else {
                // Fallback на прямое чтение localStorage
                const cart = localStorage.getItem('cart');
                const rawCart = cart ? JSON.parse(cart) : [];
                const item = rawCart.find(item => item.id === productId);
                if (item) {
                    if (count === 'all' || item.quantity <= count) {
                        const index = rawCart.indexOf(item);
                        rawCart.splice(index, 1);
                    } else {
                        item.quantity -= count;
                    }
                    localStorage.setItem('cart', JSON.stringify(rawCart));
                }
            }
        },
        submitBasket() {
            // Проверяем, что корзина не пуста
            const cart = localStorage.getItem('cart');
            const rawCart = cart ? JSON.parse(cart) : [];
            
            if (rawCart.length === 0) {
                // Показываем сообщение о пустой корзине
                alert('Корзина пуста! Добавьте товары для оформления заказа.');
                return;
            }
            
            // Переходим на страницу оформления заказа (НЕ очищаем корзину!)
            // Корзина остается нетронутой для использования на странице оформления
            location.assign('/orders/');
        },
        initCart() {
            if (window.catalogAPI) {
                const rawCart = window.catalogAPI.getCart();
                this.cartItems = this.enrichCartData(rawCart);
            } else {
                // Fallback на прямое чтение localStorage
                const cart = localStorage.getItem('cart');
                const rawCart = cart ? JSON.parse(cart) : [];
                // обновляем с сервера
                if (rawCart.length > 0) {
                    this.updateCartFromServer(rawCart).then(() => {
                            const updatedCart = JSON.parse(localStorage.getItem('cart') || '[]');
                            this.cartItems = this.enrichCartData(updatedCart);
                        }
                    );
                }
            }
        }
    },
    mounted() {
        if (window.location.pathname === '/cart/') {
            this.initCart();
        }
    },
    data() {
        return {
            cartItems: JSON.parse(localStorage.getItem('cart') || '[]')
        }
    },
    computed: {
        cartTotal() {
            return this.cartItems.reduce((sum, item) => {
                const price = parseFloat(item.price) || 0;
                const quantity = parseInt(item.quantity) || 1;
                return sum + (price * quantity);
            }, 0);
        }
    },
}
