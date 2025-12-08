# Инструкция по реализации интернет-магазина

## Обзор проекта

Согласно ТЗ, необходимо создать интернет-магазин на фреймворке Django с полным функционалом электронной коммерции. Проект должен быть "легкопереносимым" и разворачиваться через git clone, настройку .env и миграции.

## Анализ существующего проекта

### Текущее состояние
В проекте присутствует только фронтенд часть (diploma-frontend) с:
- Пустыми моделями Django
- HTML шаблонами для всех страниц
- CSS/JS стилями и скриптами
- Swagger документацией

### Что нужно создать
Полноценный Django бэкенд с API для обслуживания фронтенда, включающий:
- Модели данных
- Админ панель
- API endpoints
- Систему аутентификации
- Обработку заказов и оплаты
- Celery для асинхронных задач

## Поэтапная реализация

### Этап 1: Настройка проекта и окружения

#### 1.1 Создание виртуального окружения
```bash
cd /home/stranger/PycharmProjects/python_django_diploma
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows
```

#### 1.2 Установка зависимостей
```bash
pip install django djangorestframework django-cors-headers
pip install celery redis
pip install pillow  # для изображений
pip install python-decouple  # для работы с .env
pip install django-filter  # для фильтрации
pip install pytest pytest-django  # для тестирования
pip install faker  # для тестовых данных
```

#### 1.3 Создание requirements.txt
```bash
pip freeze > requirements.txt
```

#### 1.4 Создание .env файла
**Файл:** `/home/stranger/PycharmProjects/python_django_diploma/.env`
```env
DEBUG=True
SECRET_KEY=your-secret-key-here-change-in-production
DATABASE_URL=sqlite:///db.sqlite3
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/0
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
MEDIA_ROOT=/home/stranger/PycharmProjects/python_django_diploma/media
STATIC_ROOT=/home/stranger/PycharmProjects/python_django_diploma/static
DELIVERY_COST=200
FREE_DELIVERY_THRESHOLD=2000
EXPRESS_DELIVERY_COST=500
```

#### 1.5 Создание Django проекта
```bash
django-admin startproject diploma_backend
cd diploma_backend
python manage.py startapp core
python manage.py startapp products
python manage.py startapp orders
python manage.py startapp users
python manage.py startapp reviews
```

#### 1.6 Настройка settings.py
**Файл:** `/home/stranger/PycharmProjects/python_django_diploma/diploma-backend/diploma_backend/settings.py`

Необходимо добавить в INSTALLED_APPS:
```python
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Third party apps
    'rest_framework',
    'corsheaders',
    'django_filters',
    
    # Local apps
    'core',
    'products',
    'orders',
    'users',
    'reviews',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# Static files
STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'static')

# Cache
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
    }
}

# Celery Configuration Options
CELERY_BROKER_URL = 'redis://localhost:6379/0'
CELERY_RESULT_BACKEND = 'redis://localhost:6379/0'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE

# REST Framework
REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
}
```

### Этап 2: Создание моделей данных

#### 2.1 Пользователи (users/models.py)
```python
from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    """Расширенная модель пользователя"""
    phone = models.CharField(max_length=20, unique=True, verbose_name='Телефон')
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True, verbose_name='Аватар')
    email = models.EmailField(unique=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'phone', 'first_name', 'last_name']
    
    class Meta:
        db_table = 'users'
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"
```

#### 2.2 Категории товаров (products/models.py)
```python
from django.db import models
from django.utils.text import slugify

class Category(models.Model):
    """Категория товаров"""
    name = models.CharField(max_length=200, verbose_name='Название')
    slug = models.SlugField(unique=True, verbose_name='URL-адрес')
    description = models.TextField(blank=True, verbose_name='Описание')
    image = models.ImageField(upload_to='categories/', blank=True, verbose_name='Изображение')
    icon = models.ImageField(upload_to='categories/icons/', blank=True, verbose_name='Иконка')
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, 
                              verbose_name='Родительская категория')
    is_active = models.BooleanField(default=True, verbose_name='Активна')
    sort_order = models.IntegerField(default=0, verbose_name='Порядок сортировки')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'categories'
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['sort_order', 'name']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

class ProductImage(models.Model):
    """Изображение товара"""
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/', verbose_name='Изображение')
    alt_text = models.CharField(max_length=200, blank=True, verbose_name='Alt текст')
    is_main = models.BooleanField(default=False, verbose_name='Основное изображение')
    sort_order = models.IntegerField(default=0)
    
    class Meta:
        db_table = 'product_images'
        verbose_name = 'Изображение товара'
        verbose_name_plural = 'Изображения товаров'
        ordering = ['sort_order', 'id']
    
    def __str__(self):
        return f"Изображение {self.product.name}"

class Product(models.Model):
    """Товар"""
    name = models.CharField(max_length=200, verbose_name='Название')
    slug = models.SlugField(unique=True, verbose_name='URL-адрес')
    description = models.TextField(verbose_name='Описание')
    short_description = models.CharField(max_length=500, verbose_name='Краткое описание')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Цена')
    old_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, 
                                   verbose_name='Старая цена')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name='Категория')
    manufacturer = models.CharField(max_length=100, verbose_name='Производитель')
    is_active = models.BooleanField(default=True, verbose_name='Активен')
    is_limited_edition = models.BooleanField(default=False, verbose_name='Ограниченный тираж')
    sort_order = models.IntegerField(default=0, verbose_name='Порядок сортировки')
    purchase_count = models.IntegerField(default=0, verbose_name='Количество покупок')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        db_table = 'products'
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['sort_order', '-purchase_count', '-created_at']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    @property
    def main_image(self):
        return self.images.filter(is_main=True).first() or self.images.first()

class ProductAttribute(models.Model):
    """Характеристика товара"""
    INPUT_TYPE_CHOICES = [
        ('text', 'Текст'),
        ('select', 'Выпадающий список'),
        ('multiple', 'Множественный выбор'),
        ('checkbox', 'Чекбокс'),
    ]
    
    name = models.CharField(max_length=100, verbose_name='Название')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name='Категория')
    input_type = models.CharField(max_length=20, choices=INPUT_TYPE_CHOICES, 
                                 verbose_name='Тип ввода')
    is_filterable = models.BooleanField(default=True, verbose_name='Использовать в фильтре')
    sort_order = models.IntegerField(default=0)
    
    class Meta:
        db_table = 'product_attributes'
        verbose_name = 'Характеристика'
        verbose_name_plural = 'Характеристики'
        ordering = ['sort_order', 'name']
    
    def __str__(self):
        return f"{self.category.name} - {self.name}"

class ProductAttributeValue(models.Model):
    """Значение характеристики товара"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='Товар')
    attribute = models.ForeignKey(ProductAttribute, on_delete=models.CASCADE, verbose_name='Характеристика')
    value = models.CharField(max_length=200, verbose_name='Значение')
    
    class Meta:
        db_table = 'product_attribute_values'
        verbose_name = 'Значение характеристики'
        verbose_name_plural = 'Значения характеристик'
        unique_together = ['product', 'attribute']
    
    def __str__(self):
        return f"{self.product.name} - {self.attribute.name}: {self.value}"
```

#### 2.3 Заказы (orders/models.py)
```python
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
```

#### 2.4 Отзывы (reviews/models.py)
```python
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class Review(models.Model):
    """Отзыв на товар"""
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, 
                               related_name='reviews', verbose_name='Товар')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Пользователь')
    rating = models.PositiveIntegerField(choices=[(i, str(i)) for i in range(1, 6)], 
                                        verbose_name='Рейтинг')
    text = models.TextField(verbose_name='Текст отзыва')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    
    class Meta:
