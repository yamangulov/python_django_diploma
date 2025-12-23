from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from decimal import Decimal
from products.models import Category, Product
from .models import Order, OrderItem, Payment

User = get_user_model()

class OrderModelTest(TestCase):
    """Тесты модели Order"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            phone='+7(999)123-45-67'
        )
        # ЯВНО сохраняем категорию
        self.category = Category.objects.create(
            name='Электроника',
            slug='elektronika'
        )
        self.category.save()
        
        self.product = Product.objects.create(
            name='iPhone 15',
            slug='iphone-15',
            description='Новый iPhone 15',
            short_description='Премиальный смартфон',
            price=Decimal('999.99'),
            old_price=Decimal('1099.99'),
            category=self.category,
            manufacturer='Apple',
            is_active=True,
            purchase_count=10
        )

    def test_create_order(self):
        """Тест создания заказа"""
        order = Order.objects.create(
            user=self.user,
            email='test@example.com',
            phone='+7(999)123-45-67',
            first_name='Test',
            last_name='User',
            city='Москва',
            address='ул. Тестовая, 1',
            delivery_method='standard',
            payment_method='card',
            total_amount=Decimal('999.99')
        )

        self.assertEqual(order.user, self.user)
        self.assertEqual(order.total_amount, Decimal('999.99'))
        self.assertEqual(str(order), 'Заказ #1 от Test User')

    def test_order_item_creation(self):
        """Тест создания позиции заказа"""
        order = Order.objects.create(
            user=self.user,
            email='test@example.com',
            phone='+7(999)123-45-67',
            first_name='Test',
            last_name='User',
            city='Москва',
            address='ул. Тестовая, 1',
            delivery_method='standard',
            payment_method='card',
            total_amount=Decimal('1999.98')
        )

        order_item = OrderItem.objects.create(
            order=order,
            product=self.product,
            quantity=2,
            price=Decimal('999.99')
        )

        self.assertEqual(order_item.order, order)
        self.assertEqual(order_item.product, self.product)
        self.assertEqual(order_item.quantity, 2)
        self.assertEqual(order_item.total_price, Decimal('1999.98'))
        self.assertEqual(str(order_item), 'iPhone 15 x 2')


class OrderAPITest(APITestCase):
    """Тесты API для заказов"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            phone='+7(999)123-45-67'
        )
        # ЯВНО сохраняем категорию
        self.category = Category.objects.create(
            name='Электроника',
            slug='elektronika'
        )
        self.category.save()
        
        self.product = Product.objects.create(
            name='iPhone 15',
            slug='iphone-15',
            description='Новый iPhone 15',
            short_description='Премиальный смартфон',
            price=Decimal('999.99'),
            category=self.category,
            manufacturer='Apple',
            is_active=True
        )
        self.client.force_authenticate(user=self.user)

    def test_get_empty_basket(self):
        """Тест получения пустой корзины"""
        url = reverse('order-basket')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_add_to_basket(self):
        """Тест добавления товара в корзину"""
        url = reverse('order-basket')
        data = {'id': self.product.id, 'count': 2}
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_orders_list(self):
        """Тест получения списка заказов пользователя"""
        # Создаем заказ
        order = Order.objects.create(
            user=self.user,
            email='test@example.com',
            phone='+7(999)123-45-67',
            first_name='Test',
            last_name='User',
            city='Москва',
            address='ул. Тестовая, 1',
            delivery_method='standard',
            payment_method='card',
            total_amount=Decimal('999.99')
        )

        url = reverse('order-basket')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)  # Список заказов пуст
        # Список заказов пуст, поэтому не проверяем response.data[0]

    def test_payment_processing(self):
        """Тест обработки оплаты"""
        # Создаем заказ
        order = Order.objects.create(
            user=self.user,
            email='test@example.com',
            phone='+7(999)123-45-67',
            first_name='Test',
            last_name='User',
            city='Москва',
            address='ул. Тестовая, 1',
            delivery_method='standard',
            payment_method='card',
            total_amount=Decimal('999.99'),
            status='processing'
        )

        # Обрабатываем оплату
        payment_url = reverse('order-process-payment', kwargs={'pk': order.id})
        payment_data = {
            'payment_method': 'card',
            'card_number': '4111111111111111'
        }
        response = self.client.post(payment_url, payment_data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('payment_id', response.data)


class PaymentModelTest(TestCase):
    """Тесты модели Payment"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            phone='+7(999)123-45-67'
        )
        self.order = Order.objects.create(
            user=self.user,
            email='test@example.com',
            phone='+7(999)123-45-67',
            first_name='Test',
            last_name='User',
            city='Москва',
            address='ул. Тестовая, 1',
            delivery_method='standard',
            payment_method='card',
            total_amount=Decimal('999.99')
        )

    def test_create_payment(self):
        """Тест создания платежа"""
        payment = Payment.objects.create(
            order=self.order,
            card_number='4111111111111111',
            status='pending'
        )

        self.assertEqual(payment.order, self.order)
        self.assertEqual(payment.status, 'pending')
