from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class Order(models.Model):
    """Заказ"""
    STATUS_CHOICES = [
        ('pending', 'Ожидает оплаты'),
        ('paid', 'Оплачен'),
        ('processing', 'В обработке'),
        ('shipped', 'Отправлен'),
        ('delivered', 'Доставлен'),
        ('cancelled', 'Отменен'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('card', 'Онлайн картой'),
        ('random_account', 'Онлайн со случайного чужого счёта'),
    ]
    
    DELIVERY_METHOD_CHOICES = [
        ('standard', 'Доставка'),
        ('express', 'Экспресс-доставка'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, 
                            verbose_name='Пользователь')
    email = models.EmailField(verbose_name='Email')
    phone = models.CharField(max_length=20, verbose_name='Телефон')
    first_name = models.CharField(max_length=100, verbose_name='Имя')
    last_name = models.CharField(max_length=100, verbose_name='Фамилия')
    city = models.CharField(max_length=100, verbose_name='Город')
    address = models.CharField(max_length=200, verbose_name='Адрес')
    delivery_method = models.CharField(max_length=20, choices=DELIVERY_METHOD_CHOICES, 
                                      verbose_name='Способ доставки')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, 
                                     verbose_name='Способ оплаты')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Общая сумма')
    delivery_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0, 
                                       verbose_name='Стоимость доставки')
    comment = models.TextField(blank=True, verbose_name='Комментарий к заказу')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', 
                             verbose_name='Статус')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    
    class Meta:
        db_table = 'orders'
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Заказ #{self.id} от {self.first_name} {self.last_name}"

class OrderItem(models.Model):
    """Позиция заказа"""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', 
                             verbose_name='Заказ')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, verbose_name='Товар')
    quantity = models.PositiveIntegerField(verbose_name='Количество')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Цена')
    
    class Meta:
        db_table = 'order_items'
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказов'
    
    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    
    @property
    def total_price(self):
        return self.quantity * self.price

class Payment(models.Model):
    """Оплата"""
    STATUS_CHOICES = [
        ('pending', 'Ожидает подтверждения'),
        ('success', 'Успешно'),
        ('failed', 'Ошибка'),
    ]
    
    order = models.OneToOneField(Order, on_delete=models.CASCADE, verbose_name='Заказ')
    card_number = models.CharField(max_length=16, blank=True, verbose_name='Номер карты')
    account_number = models.CharField(max_length=16, blank=True, verbose_name='Номер счёта')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', 
                             verbose_name='Статус')
    error_message = models.TextField(blank=True, verbose_name='Сообщение об ошибке')
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name='Дата обработки')
    
    class Meta:
        db_table = 'payments'
        verbose_name = 'Оплата'
        verbose_name_plural = 'Оплаты'
    
    def __str__(self):
        return f"Оплата для заказа #{self.order.id}"
