# Инструкция по реализации интернет-магазина - Часть 2

## Продолжение Этапа 2: Создание моделей данных

#### 2.4 Отзывы (reviews/models.py) - завершение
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
        db_table = 'reviews'
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        unique_together = ['product', 'user']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Отзыв {self.user.username} на {self.product.name}"
```

### Этап 3: Создание миграций и настройка базы данных

#### 3.1 Создание миграций
```bash
cd /home/stranger/PycharmProjects/python_django_diploma/diploma-backend
python manage.py makemigrations users
python manage.py makemigrations products
python manage.py makemigrations orders
python manage.py makemigrations reviews
python manage.py makemigrations core
```

#### 3.2 Применение миграций
```bash
python manage.py migrate
```

#### 3.3 Создание суперпользователя
```bash
python manage.py createsuperuser
```

### Этап 4: Настройка админки

#### 4.1 Настройка админки пользователей (users/admin.py)
```python
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'phone', 'is_staff', 'is_active')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'phone')
    readonly_fields = ('date_joined', 'last_login')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Дополнительная информация', {'fields': ('phone', 'avatar')}),
    )
    filter_horizontal = ('groups', 'user_permissions',)
```

#### 4.2 Настройка админки товаров (products/admin.py)
```python
from django.contrib import admin
from .models import Category, Product, ProductImage, ProductAttribute, ProductAttributeValue

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1

class ProductAttributeValueInline(admin.TabularInline):
    model = ProductAttributeValue
    extra = 1

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'old_price', 'is_active', 'is_limited_edition', 'purchase_count')
    list_filter = ('category', 'is_active', 'is_limited_edition', 'manufacturer')
    search_fields = ('name', 'description', 'manufacturer')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductImageInline, ProductAttributeValueInline]
    list_editable = ('is_active', 'is_limited_edition')
    readonly_fields = ('purchase_count', 'created_at', 'updated_at')
    
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'is_active', 'sort_order')
    list_filter = ('is_active', 'parent')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('is_active', 'sort_order')

@admin.register(ProductAttribute)
class ProductAttributeAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'input_type', 'is_filterable', 'sort_order')
    list_filter = ('category', 'input_type', 'is_filterable')
    search_fields = ('name',)
    list_editable = ('is_filterable', 'sort_order')

@admin.register(ProductAttributeValue)
class ProductAttributeValueAdmin(admin.ModelAdmin):
    list_display = ('product', 'attribute', 'value')
    list_filter = ('attribute',)
    search_fields = ('product__name', 'value')
```

#### 4.3 Настройка админки заказов (orders/admin.py)
```python
from django.contrib import admin
from .models import Order, OrderItem, Payment

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('price', 'total_price')
    
    def total_price(self, obj):
        return obj.total_price

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'email', 'first_name', 'last_name', 'total_amount', 'delivery_method', 'payment_method', 'status', 'created_at')
    list_filter = ('status', 'delivery_method', 'payment_method', 'created_at')
    search_fields = ('email', 'first_name', 'last_name', 'phone')
    readonly_fields = ('created_at', 'total_amount')
    inlines = [OrderItemInline]
    list_editable = ('status',)
    
    fieldsets = (
        ('Информация о пользователе', {
            'fields': ('user', 'email', 'phone', 'first_name', 'last_name')
        }),
        ('Адрес доставки', {
            'fields': ('city', 'address')
        }),
        ('Детали заказа', {
            'fields': ('delivery_method', 'payment_method', 'total_amount', 'delivery_cost', 'comment')
        }),
        ('Статус', {
            'fields': ('status', 'created_at')
        }),
    )

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('order', 'status', 'processed_at', 'payment_method')
    list_filter = ('status', 'processed_at')
    search_fields = ('order__id', 'card_number', 'account_number')
    readonly_fields = ('processed_at',)
    
    def payment_method(self, obj):
        return obj.order.get_payment_method_display()
```

#### 4.4 Настройка админки отзывов (reviews/admin.py)
```python
from django.contrib import admin
from .models import Review

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('product__name', 'user__username', 'text')
    readonly_fields = ('created_at',)
```

### Этап 5: Создание API endpoints

#### 5.1 Сериализаторы (products/serializers.py)
```python
from rest_framework import serializers
from .models import Category, Product, ProductImage, ProductAttribute, ProductAttributeValue

class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'alt_text', 'is_main']

class ProductAttributeValueSerializer(serializers.ModelSerializer):
    attribute_name = serializers.CharField(source='attribute.name', read_only=True)
    
    class Meta:
        model = ProductAttributeValue
        fields = ['id', 'attribute', 'attribute_name', 'value']

class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    attributes = ProductAttributeValueSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    main_image_url = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = [
            'id', 'name', 'slug', 'description', 'short_description',
            'price', 'old_price', 'category', 'category_name', 'manufacturer',
            'is_active', 'is_limited_edition', 'sort_order', 'purchase_count',
            'created_at', 'updated_at', 'images', 'attributes',
            'main_image_url', 'review_count', 'average_rating'
        ]
    
    def get_main_image_url(self, obj):
        if obj.main_image:
            return obj.main_image.image.url
        return None
    
    def get_review_count(self, obj):
        return obj.reviews.count()
    
    def get_average_rating(self, obj):
        reviews = obj.reviews.all()
        if reviews:
            return sum(review.rating for review in reviews) / len(reviews)
        return 0

class CategorySerializer(serializers.ModelSerializer):
    products_count = serializers.SerializerMethodField()
    subcategories = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'image', 'icon', 
                 'parent', 'is_active', 'sort_order', 'products_count', 'subcategories']
    
    def get_products_count(self, obj):
        return obj.products.filter(is_active=True).count()
    
    def get_subcategories(self, obj):
        subcategories = obj.children.filter(is_active=True)
        return CategorySerializer(subcategories, many=True).data

class ProductAttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductAttribute
        fields = ['id', 'name', 'input_type', 'is_filterable', 'sort_order']
```

#### 5.2 Представления товаров (products/views.py)
```python
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Avg, Count
from .models import Category, Product, ProductAttributeValue
from .serializers import (
    CategorySerializer, ProductSerializer, ProductAttributeSerializer,
    ProductAttributeValueSerializer
)

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.filter(is_active=True).prefetch_related('children')
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'slug'

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.filter(is_active=True).prefetch_related(
        'images', 'attributes', 'category', 'reviews'
    ).annotate(
        average_rating=Avg('reviews__rating'),
        review_count=Count('reviews')
    )
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'slug'
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['category', 'manufacturer', 'price']
    search_fields = ['name', 'description', 'manufacturer']
    ordering_fields = ['price', 'created_at', 'purchase_count', 'average_rating']
    ordering = ['sort_order', '-purchase_count']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Фильтрация по характеристикам
        attributes = self.request.query_params.getlist('attributes')
        if attributes:
            queryset = queryset.filter(
                attributes__value__in=attributes
            ).distinct()
        
        # Фильтрация по ценовому диапазону
        min_price = self.request.query_params.get('min_price')
        max_price = self.request.query_params.get('max_price')
        
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)
        
        # Поиск по названию
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | 
                Q(description__icontains=search)
            )
        
        return queryset
    
    @action(detail=True, methods=['get'])
    def reviews(self, request, slug=None):
        product = self.get_object()
        reviews = product.reviews.select_related('user')
        from reviews.serializers import ReviewSerializer
        serializer = ReviewSerializer(reviews, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def add_to_cart(self, request, slug=None):
        product = self.get_object()
        quantity = int(request.data.get('quantity', 1))
        
        # Логика добавления в корзину
        # Здесь можно интегрировать с системой корзины
        return Response({
            'message': f'Товар {product.name} добавлен в корзину',
            'quantity': quantity
        })

class ProductAttributeValueViewSet(viewsets.ModelViewSet):
    queryset = ProductAttributeValue.objects.all()
    serializer_class = ProductAttributeValueSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        return queryset
```

#### 5.3 Сериализаторы для отзывов (reviews/serializers.py)
```python
from rest_framework import serializers
from .models import Review

class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = Review
        fields = ['id', 'product', 'user', 'user_name', 'user_username', 
                 'rating', 'text', 'created_at']
        read_only_fields = ['user', 'created_at']
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)
```

#### 5.4 Представления для отзывов (reviews/views.py)
```python
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from products.models import Product
from .models import Review
from .serializers import ReviewSerializer

class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        return queryset
    
    @action(detail=False, methods=['post'])
    def create_review(self, request):
        product_id = request.data.get('product_id')
        rating = request.data.get('rating')
        text = request.data.get('text')
        
        if not all([product_id, rating, text]):
            return Response({
                'error': 'product_id, rating и text обязательны'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        product = get_object_or_404(Product, id=product_id)
        
        # Проверяем, что пользователь не оставлял отзыв на этот товар
        if Review.objects.filter(user=request.user, product=product).exists():
            return Response({
                'error': 'Вы уже оставили отзыв на этот товар'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        review = Review.objects.create(
            user=request.user,
            product=product,
            rating=rating,
            text=text
        )
        
        serializer = ReviewSerializer(review)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
```

### Этап 6: URL конфигурация

#### 6.1 Основные URL (diploma_backend/urls.py)
```python
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/products/', include('products.urls')),
    path('api/orders/', include('orders.urls')),
    path('api/reviews/', include('reviews.urls')),
    path('api/auth/', include('users.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
```

#### 6.2 URL товаров (products/urls.py)
```python
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'categories', views.CategoryViewSet)
router.register(r'products', views.ProductViewSet)
router.register(r'attributes', views.ProductAttributeValueViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
```

#### 6.3 URL отзывов (reviews/urls.py)
```python
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'', views.ReviewViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
```

#### 6.4 URL пользователей (users/urls.py)
```python
from django.urls import path
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()

urlpatterns = [
    path('', include(router.urls)),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout
