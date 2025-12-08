from rest_framework import viewsets, status
from decimal import Decimal
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.contrib.auth import get_user_model
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.utils import timezone
from products.models import Product
from .models import Order, OrderItem, Payment
from .serializers import (
    OrderSerializer, CreateOrderSerializer, CartItemSerializer,
    PaymentProcessSerializer, OrderItemSerializer
)
from orders.tasks import process_payment_async

User = get_user_model()

class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)
    
    def transform_to_frontend_format(self, data):
        """Преобразование данных заказа в формат фронтенда (camelCase)"""
        products = []
        if 'items' in data and data['items']:
            for item in data['items']:
                product_data = {
                    'id': item.get('product'),
                    'category': None,
                    'price': float(item.get('price', 0)),
                    'count': item.get('quantity', 0),
                    'date': data.get('created_at', ''),
                    'title': item.get('product_name', ''),
                    'description': item.get('product_name', ''),
                    'freeDelivery': False,
                    'images': [],
                    'tags': [],
                    'reviews': 0,
                    'rating': 0
                }
                
                if item.get('product_image'):
                    product_data['images'].append({
                        'src': item['product_image'],
                        'alt': item.get('product_name', '')
                    })
                
                products.append(product_data)
        
        frontend_data = {
            'id': data.get('id'),
            'createdAt': data.get('created_at', ''),
            'fullName': f"{data.get('first_name', '')} {data.get('last_name', '')}".strip(),
            'phone': data.get('phone', ''),
            'email': data.get('email', ''),
            'deliveryType': data.get('delivery_method', ''),
            'city': data.get('city', ''),
            'address': data.get('address', ''),
            'paymentType': data.get('payment_method', ''),
            'status': data.get('status', ''),
            'totalCost': float(data.get('total_amount', 0)),
            'products': products,
            'paymentError': None
        }
        
        if data.get('payment') and data['payment'].get('error_message'):
            frontend_data['paymentError'] = data['payment']['error_message']
        
        return frontend_data

    def retrieve(self, request, pk=None):
        """Получить детальную информацию о заказе"""
        order = self.get_object()
        serializer = self.get_serializer(order)
        frontend_data = self.transform_to_frontend_format(serializer.data)
        return Response(frontend_data)

    def list(self, request):
        """Получить историю заказов пользователя"""
        orders = self.get_queryset().exclude(status='pending')
        serializer = self.get_serializer(orders, many=True)
        # Преобразуем каждый заказ в формат фронтенда
        frontend_data = [self.transform_to_frontend_format(order_data) for order_data in serializer.data]
        return Response(frontend_data)

    def create(self, request):
        """Создать заказ из корзины с данными формы (новая логика пошагового оформления)"""
        # Frontend отправляет данные формы + товары: {fullName, phone, email, deliveryType, city, address, paymentType, products: [...]}
        cart_items = request.data.get('products', [])
        
        # Получаем данные формы для заказа
        order_data = {
            'email': request.data.get('email', request.user.email),
            'phone': request.data.get('phone', ''),
            'first_name': request.data.get('fullName', '').split(' ')[0] if request.data.get('fullName') else '',
            'last_name': request.data.get('fullName', '').split(' ')[1] if request.data.get('fullName') and ' ' in request.data.get('fullName') else '',
            'city': request.data.get('city', ''),
            'address': request.data.get('address', ''),
            'delivery_method': 'express' if request.data.get('deliveryType') == 'express' else 'standard',
            'payment_method': 'someone' if request.data.get('paymentType') == 'someone' else 'card'
        }
        
        # Валидируем данные заказа
        # serializer = CreateOrderSerializer(data=order_data)
        # if not serializer.is_valid():
        #     return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            # Создаем новый заказ
            order = Order.objects.create(
                user=request.user,
                email=request.user.email,
                phone=getattr(request.user, 'phone', ''),
                first_name=getattr(request.user, 'first_name', ''),
                last_name=getattr(request.user, 'last_name', ''),
                city='',
                address='',
                delivery_method='standard',
                payment_method='card',
                status='processing',
                total_amount=Decimal('0.00')
            )

            total_amount = Decimal('0.00')

            # Добавляем товары в заказ (ИСПРАВЛЕНО для frontend с id)
            for item_data in cart_items:
                product_id = item_data.get('id')
                quantity = item_data.get('quantity', 1)
                
                if not product_id:
                    continue
                    
                try:
                    product = Product.objects.get(id=product_id, is_active=True)
                    order_item = OrderItem.objects.create(
                        order=order,
                        product=product,
                        quantity=quantity,
                        price=product.price
                    )
                    total_amount += order_item.total_price
                except Product.DoesNotExist:
                    continue

            order.total_amount = total_amount
            order.save()

            # Возвращаем orderId как ожидает фронтенд
            return Response({
                'orderId': order.id
            })

    # ИСПРАВЛЕННЫЙ МЕТОД для /api/order/{order_id}/ (POST)
    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """Подтвердить заказ"""
        order = self.get_object()
        
        # Обновляем данные заказа из запроса
        serializer = CreateOrderSerializer(data=request.data)
        if serializer.is_valid():
            with transaction.atomic():
                for attr, value in serializer.validated_data.items():
                    setattr(order, attr, value)
                
                order.status = 'processing'
                order.save()
                
                serializer = self.get_serializer(order)
                return Response({
                    'orderId': order.id,
                    'order': serializer.data
                })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # def process_payment(self, request, pk=None):
    #     """Оплатить заказ (оба способа: карта и случайный счет)"""
    #     order = get_object_or_404(Order, id=pk)
    #
    #     if order.status not in ['processing', 'pending']:
    #         return Response(
    #             {'error': 'Оплата невозможна для данного статуса заказа'},
    #             status=status.HTTP_400_BAD_REQUEST
    #         )
    #
    #     # Ожидаем данные от фронтенда:
    #     # Для карты: {name, number, year, month, code}
    #     # Для счета: {number}
    #     payment_data = request.data
    #
    #     # Создаем или обновляем запись об оплате
    #     payment, created = Payment.objects.get_or_create(order=order)
    #     payment.status = 'pending'
    #
    #     # Сохраняем номер (карты или счета) - только первые 4 цифры для безопасности
    #     number = payment_data.get('number', '')
    #     if number:
    #         # Удаляем пробелы и сохраняем только первые 4 цифры
    #         clean_number = ''.join(filter(str.isdigit, str(number)))
    #         payment.card_number = clean_number[:4] if clean_number else ''
    #
    #         # Сохраняем номер счета, если это оплата со счета
    #         if 'name' not in payment_data:  # Признак оплаты со счета
    #             payment.account_number = clean_number[:8] if len(clean_number) <= 8 else ''
    #
    #     # Имитируем успешную оплату
    #     payment.status = 'success'
    #     payment.processed_at = timezone.now()
    #     payment.save()
    #
    #     # Обновляем статус заказа
    #     order.status = 'paid'
    #     order.save()
    #
    #     return Response({
    #         'message': 'Платеж успешно обработан',
    #         'orderId': order.id,
    #         'paymentStatus': 'success'
    #     })

    def process_payment(self, request, pk=None):
        """Оплатить заказ асинхронно через Celery (оба способа: карта и случайный счет)"""

        order = get_object_or_404(Order, id=pk)

        if order.status not in ['processing', 'pending']:
            return Response(
                {'error': 'Оплата невозможна для данного статуса заказа'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Ожидаем данные от фронтенда:
        # Для карты: {name, number, year, month, code}
        # Для счета: {number}
        payment_data = request.data

        # Валидация: проверяем наличие номера платежа
        number = payment_data.get('number', '')
        if not number:
            return Response(
                {'error': 'Не указан номер карты или счёта'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Валидация: только цифры, до 8 символов (из ТЗ)
        clean_number = ''.join(filter(str.isdigit, str(number)))
        if len(clean_number) > 8:
            return Response(
                {'error': 'Номер не должен превышать 8 цифр'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not clean_number:
            return Response(
                {'error': 'Номер должен содержать цифры'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Создаём или обновляем запись об оплате
        payment, created = Payment.objects.get_or_create(order=order)
        payment.status = 'pending'

        # Определяем тип оплаты и сохраняем данные
        payment_type = 'card'
        if 'name' in payment_data:
            # Оплата картой - сохраняем первые 4 цифры для безопасности
            payment.card_number = clean_number[:4]
            payment_type = 'card'
        else:
            # Оплата со случайного счёта
            payment.account_number = clean_number[:8]
            payment_type = 'random_account'

        payment.save()

        # Запускаем асинхронную обработку через Celery
        task = process_payment_async.delay(order.id, clean_number, payment_type)

        return Response({
            'message': 'Платёж поставлен в очередь на обработку',
            'orderId': order.id,
            'paymentStatus': 'pending',
            'taskId': task.id
        })

    @action(detail=False, methods=['get', 'post', 'delete'])
    @method_decorator(csrf_exempt)
    def basket(self, request):
        """Получить корзину, добавить товар или удалить товар"""
        if request.method == 'GET':
            """Получить корзину - алиас для current"""
            order, created = Order.objects.get_or_create(
                user=request.user,
                status='pending',
                defaults={
                    'email': '',
                    'phone': '',
                    'first_name': '',
                    'last_name': '',
                    'city': '',
                    'address': '',
                    'delivery_method': 'standard',
                    'payment_method': 'card',
                    'total_amount': 0,
                }
            )
            # Возвращаем элементы корзины в формате, который ожидает фронтенд
            basket_items = []
            for item in order.items.all():
                basket_items.append({
                    'id': item.product.id,
                    'title': item.product.name,
                    'price': item.price,
                    'count': item.quantity,
                    'image': {
                        'src': item.product.main_image.image.url if item.product.main_image else None,
                        'alt': item.product.name
                    } if item.product.main_image else None
                })

            return Response(basket_items)

        elif request.method == 'POST':
            """Добавить товар в корзину"""
            # Frontend отправляет {id, count}, но serializer ожидает {product_id, quantity}
            data = request.data.copy()
            if 'id' in data:
                data['product_id'] = data['id']
                data['quantity'] = data.get('count', 1)

            serializer = CartItemSerializer(data=data)
            if serializer.is_valid():
                product_id = serializer.validated_data['product_id']
                count = serializer.validated_data['quantity']

                product = get_object_or_404(Product, id=product_id, is_active=True)

                # Получаем или создаем заказ
                order, created = Order.objects.get_or_create(
                    user=request.user,
                    status='pending',
                    defaults={
                        'email': '',
                        'phone': '',
                        'first_name': '',
                        'last_name': '',
                        'city': '',
                        'address': '',
                        'delivery_method': 'standard',
                        'payment_method': 'card',
                        'total_amount': Decimal('0.00'),
                    }
                )

                # Добавляем или обновляем товар в заказе
                order_item, created = OrderItem.objects.get_or_create(
                    order=order,
                    product=product,
                    defaults={'quantity': count, 'price': product.price}
                )

                if not created:
                    order_item.quantity += count
                    order_item.save()

                # Пересчитываем общую сумму
                self._update_order_total(order)

                # Возвращаем обновленную корзину
                basket_items = []
                for item in order.items.all():
                    basket_items.append({
                        'id': item.product.id,
                        'title': item.product.name,
                        'price': item.price,
                        'count': item.quantity,
                        'image': {
                            'src': item.product.main_image.image.url if item.product.main_image else None,
                            'alt': item.product.name
                        } if item.product.main_image else None
                    })

                return Response(basket_items)

        elif request.method == 'DELETE':
            """Удалить товар из корзины"""
            product_id = request.data.get('id')
            count = request.data.get('count', 1)

            order = get_object_or_404(
                Order,
                user=request.user,
                status='pending'
            )

            order_item = get_object_or_404(OrderItem, order=order, product_id=product_id)

            if order_item.quantity <= count:
                order_item.delete()
            else:
                order_item.quantity -= count
                order_item.save()

            # Пересчитываем общую сумму
            self._update_order_total(order)

            # Возвращаем обновленную корзину
            basket_items = []
            for item in order.items.all():
                basket_items.append({
                    'id': item.product.id,
                    'title': item.product.name,
                    'price': item.price,
                    'count': item.quantity,
                    'image': {
                        'src': item.product.main_image.image.url if item.product.main_image else None,
                        'alt': item.product.name
                    } if item.product.main_image else None
                })

            return Response(basket_items)

    @action(detail=False, methods=['get'])
    def current(self, request):
        """Получить текущий активный заказ (в корзине)"""
        order, created = Order.objects.get_or_create(
            user=request.user,
            status='pending'
        )
        serializer = self.get_serializer(order)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def create_order(self, request):
        """Создать заказ из корзины"""
        serializer = CreateOrderSerializer(data=request.data)
        if serializer.is_valid():
            with transaction.atomic():
                # Получаем корзину
                order = get_object_or_404(
                    Order,
                    user=request.user,
                    status='pending'
                )

                if not order.items.exists():
                    return Response(
                        {'error': 'Корзина пуста'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Обновляем данные заказа
                for attr, value in serializer.validated_data.items():
                    setattr(order, attr, value)

                order.status = 'processing'
                order.save()

                serializer = self.get_serializer(order)
                return Response({
                    'message': 'Заказ успешно создан',
                    'order': serializer.data
                })

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'])
    def payment_status(self, request, pk=None):
        """Получить статус оплаты"""
        order = self.get_object()

        try:
            payment = Payment.objects.get(order=order)
            return Response({
                'payment_status': payment.status,
                'error_message': payment.error_message,
                'processed_at': payment.processed_at.isoformat() if payment.processed_at else None
            })
        except Payment.DoesNotExist:
            return Response({
                'error': 'Платеж не найден'
            }, status=status.HTTP_404_NOT_FOUND)

    def _update_order_total(self, order):
        """Пересчитать общую сумму заказа"""
        total = sum(item.total_price for item in order.items.all())
        order.total_amount = total

        # Рассчитываем стоимость доставки
        from django.conf import settings
        delivery_cost = 0

        if order.delivery_method == 'standard':
            delivery_cost = getattr(settings, 'DELIVERY_COST', 200)
            if total >= getattr(settings, 'FREE_DELIVERY_THRESHOLD', 2000):
                delivery_cost = 0
        elif order.delivery_method == 'express':
            delivery_cost = getattr(settings, 'EXPRESS_DELIVERY_COST', 500)
