var mix = {
    methods: {
        getOrder(orderId) {
            if (typeof orderId !== 'number') return
            this.getData(`/api/order/${orderId}/`)
                .then(data => {
                    this.orderId = data.id
                    this.createdAt = data.createdAt
                    this.fullName = data.fullName
                    this.phone = data.phone
                    this.email = data.email
                    this.deliveryType = data.deliveryType
                    this.city = data.city
                    this.address = data.address
                    this.paymentType = data.paymentType
                    this.status = data.status
                    this.totalCost = data.totalCost
                    this.products = data.products
                    this.paymentError = data.paymentError || null
                    console.log('Order data loaded:', data)
                })
                .catch(error => {
                    console.error('Error loading order:', error)
                })
        },
        confirmOrder() {
            // Собираем все данные для создания заказа
            const orderData = {
                fullName: this.fullName,
                phone: this.phone,
                email: this.email,
                deliveryType: this.deliveryType,
                city: this.city,
                address: this.address,
                paymentType: this.paymentType,
                products: this.products
            };

            // Отправляем данные на эндпойнт создания заказа
            this.postData('/api/orders/', orderData)
                .then(({data: {orderId}}) => {
                    // Очищаем данные заказа и корзины из localStorage
                    localStorage.removeItem('order_data');
                    localStorage.removeItem('cart');

                    alert('Заказ создан успешно!')
                    location.replace(`/payment/${orderId}/`)
                })
                .catch((error) => {
                    console.warn('Ошибка при создании заказа:', error)
                    alert('Ошибка при создании заказа. Попробуйте еще раз.')
                })
        },
        auth() {
            const username = document.querySelector('#username').value
            const password = document.querySelector('#password').value
            this.postData('/api/sign-in/', {username, password})
                .then(({data, status}) => {
                    // Сохранить данные пользователя в localStorage
                    if (data.user) {
                        localStorage.setItem('user_data', JSON.stringify(data.user));
                    }

                    // Проверяем авторизацию и показываем форму оформления
                    this.initOrderPage();

                    // Немедленно скрываем форму авторизации
                    document.getElementById('auth-form').style.display = 'none';
                    // После успешной авторизации показываем форму заказа
                    document.getElementById('order-form').style.display = 'block';
                    // Показываем прогресс-бар
                    document.getElementById('progress-bar').style.display = 'block';


                })
                .catch(() => {
                    alert('Ошибка авторизации')
                })
        },

        // Загрузка корзины для отображения товаров на странице оформления
        loadCart() {
            // Получаем данные корзины из localStorage
            const rawCart = JSON.parse(localStorage.getItem('cart') || '[]');
            // Преобразуем для отображения в формате products
            this.products = rawCart.map(item => ({
                id: item.id,
                title: item.name || `Product ${item.id}`,
                description: 'Товар в корзине',
                price: item.price || 0,
                count: item.quantity || 1,
                images: item.images || [{src: '/static/frontend/assets/img/logo.png', alt: item.name}]
            }));
        },

        // Загрузка данных пользователя для автоподстановки
        loadUserProfile() {
            const userDataString = localStorage.getItem('user_data');

            // Безопасная проверка наличия данных
            if (!userDataString || userDataString === 'null' || userDataString === 'undefined') {
                return;
            }

            try {
                const userData = JSON.parse(userDataString);
                if (userData) {
                    // Автоподставляем данные пользователя
                    this.fullName = userData.first_name && userData.last_name
                        ? `${userData.first_name} ${userData.last_name}`
                        : userData.first_name || userData.username || '';
                    this.phone = userData.phone || '';
                    this.email = userData.email || '';
                }
            } catch (e) {
                console.warn('Ошибка парсинга user_data:', e);
            }
        },

        // Сохранение данных заказа в localStorage при переходе между шагами
        saveOrderData() {
            const orderData = {
                fullName: this.fullName,
                phone: this.phone,
                email: this.email,
                deliveryType: this.deliveryType,
                city: this.city,
                address: this.address,
                paymentType: this.paymentType
            };
            localStorage.setItem('order_data', JSON.stringify(orderData));
        },

        // Загрузка данных заказа из localStorage
        loadOrderData() {
            const orderDataString = localStorage.getItem('order_data');

            // Безопасная проверка наличия данных
            if (!orderDataString || orderDataString === 'null' || orderDataString === 'undefined') {
                return;
            }

            try {
                const orderData = JSON.parse(orderDataString);
                if (orderData) {
                    this.fullName = orderData.fullName || '';
                    this.phone = orderData.phone || '';
                    this.email = orderData.email || '';
                    this.deliveryType = orderData.deliveryType || 'ordinary';
                    this.city = orderData.city || '';
                    this.address = orderData.address || '';
                    this.paymentType = orderData.paymentType || 'online';
                }
            } catch (e) {
                console.warn('Ошибка парсинга order_data:', e);
            }
        },

        // Переход к следующему шагу оформления заказа
        nextStep(stepNumber) {
            // Сохраняем данные перед переходом
            this.saveOrderData();
            // Показываем соответствующий блок
            this.showStep(stepNumber);
        },


        // Показ определенного шага
        showStep(stepNumber) {
            // Скрываем все блоки
            const blocks = document.querySelectorAll('.Order-block');
            blocks.forEach(block => {
                block.classList.remove('Order-block_OPEN');
            });

            // Показываем нужный блок
            const targetStep = document.querySelector(`#step${stepNumber}`);
            if (targetStep) {
                targetStep.classList.add('Order-block_OPEN');
            }
        },

        // Метод для инициализации страницы оформления заказа
        initOrderPage() {
            // Загружаем корзину для отображения товаров
            this.loadCart();

            // Загружаем данные пользователя только если пользователь авторизован
            if (localStorage.getItem('user_data')) {
                this.loadUserProfile();
            }

            // Загружаем данные заказа только если есть сохраненные данные
            if (localStorage.getItem('order_data')) {
                this.loadOrderData();
            }

            this.showStep(1);

            // Всегда скрываем форму заказа по умолчанию
            // и показываем форму авторизации
            document.getElementById('order-form').style.display = 'none';
            document.getElementById('auth-form').style.display = 'block';
            // Скрываем прогресс-бар по умолчанию
            document.getElementById('progress-bar').style.display = 'none';


            // // Проверяем авторизацию и показываем нужную форму
            // if (localStorage.getItem('user_data')) {
            //     // Пользователь авторизован - скрываем форму авторизации
            //     document.getElementById('auth-form').style.display = 'none';
            // } else {
            //     // Пользователь не авторизован - показываем форму авторизации
            //     document.getElementById('auth-form').style.display = 'block';
            // }

        }
    },
    mounted() {
        // Страница создания нового заказа
        if (location.pathname === '/orders/' || location.pathname === '/orders') {
            // Инициализируем страницу оформления заказа
            this.initOrderPage();
        } 
        // Страница просмотра существующего заказа
        else if (location.pathname.startsWith('/order-detail/')) {
            const orderId = location.pathname.replace('/order-detail/', '').replace('/', '')
            this.orderId = orderId.length ? Number(orderId) : null
            if (this.orderId) {
                this.getOrder(this.orderId);
            }
        }
    },
    data() {
        return {
            orderId: null,
            createdAt: null,
            fullName: null,
            phone: null,
            email: null,
            deliveryType: null,
            city: null,
            address: null,
            paymentType: null,
            status: null,
            totalCost: null,
            products: [],
            paymentError: null,
        }
    },
}
