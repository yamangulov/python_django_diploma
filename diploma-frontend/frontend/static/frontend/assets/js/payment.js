var mix = {
	methods: {
		submitPayment() {
			const orderId = location.pathname.startsWith('/payment/')
				? Number(location.pathname.replace('/payment/', '').replace('/', ''))
				: null
			
			// Формируем данные в зависимости от типа оплаты
			let paymentData;
			if (this.paymentType === 'online') {
				// Оплата картой
				paymentData = {
					name: this.name,
					number: this.number,
					year: this.year,
					month: this.month,
					code: this.code
				};
			} else {
				// Оплата со случайного счета
				paymentData = {
					number: this.accountNumber.replace(/\s+/g, '') // Удаляем пробелы
				};
			}
			
			this.postData(`/api/payment/${orderId}/`, paymentData)
				.then(() => {
					alert('Успешная оплата')
					// Очищаем поля
					this.number = ''
					this.name = ''
					this.year = ''
					this.month = ''
					this.code = ''
					this.accountNumber = ''
					location.assign(`/order-detail/${orderId}/`)
				})
				.catch(() => {
					console.warn('Ошибка при оплате')
					alert('Ошибка при оплате. Попробуйте еще раз.')
				})
		},
		generateRandomAccount() {
			// Генерируем случайное 8-значное число
			this.accountNumber = String(Math.floor(10000000 + Math.random() * 90000000))
		}
	},
	mounted() {
		// Получаем paymentType из localStorage
		const orderDataString = localStorage.getItem('order_data');
		if (orderDataString) {
			try {
				const orderData = JSON.parse(orderDataString);
				this.paymentType = orderData.paymentType || 'online';
			} catch (e) {
				console.warn('Ошибка парсинга order_data:', e);
				this.paymentType = 'online';
			}
		}
	},
	data() {
		return {
			paymentType: 'online',
			// Для карты
			number: '',
			month: '',
			year: '',
			name: '',
			code: '',
			// Для счета
			accountNumber: ''
		}
	}
}
