from django.contrib.auth import get_user_model
from django.db.models import Q, Avg, Count
from django.http import JsonResponse
from django.views.generic import View
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticatedOrReadOnly, AllowAny
from rest_framework.response import Response
from reviews.serializers import ReviewSerializer

from .models import Category, Product, ProductAttributeValue, Tag, Banner, ShoppingCartItem
from .serializers import (
    CategorySerializer, ProductSerializer, ProductAttributeValueSerializer, TagSerializer, BannerSerializer,
    ShoppingCartItemSerializer
)
from .serializers import CartProductSerializer

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'slug'


class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.filter(is_active=True)
    serializer_class = TagSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class BannerViewSet(viewsets.ModelViewSet):
    queryset = Banner.objects.filter(is_active=True)
    serializer_class = BannerSerializer
    permission_classes = [AllowAny]
    ordering = ['sort_order']


class ShoppingCartViewSet(viewsets.ModelViewSet):
    serializer_class = ShoppingCartItemSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        session_id = self.request.query_params.get('session_id')
        if session_id:
            return ShoppingCartItem.objects.filter(user_session=session_id)
        return ShoppingCartItem.objects.none()

    def create(self, request, *args, **kwargs):
        session_id = request.data.get('session_id')
        product_id = request.data.get('product_id')
        quantity = int(request.data.get('quantity', 1))

        try:
            product = Product.objects.get(id=product_id, is_active=True)
            cart_item, created = ShoppingCartItem.objects.get_or_create(
                user_session=session_id,
                product=product,
                defaults={'quantity': quantity}
            )

            if not created:
                cart_item.quantity += quantity
                cart_item.save()

            serializer = self.get_serializer(cart_item)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        except Product.DoesNotExist:
            return Response(
                {'error': 'Товар не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

    # Временно убраны @action методы для избежания конфликтов
    pass


# СПЕЦИАЛЬНЫЙ VIEW ДЛЯ ПОЛУЧЕНИЯ ТОВАРА ПО ID (НЕ ТРОГАЕТ ОСНОВНОЙ КАТАЛОГ)
class ProductByIdView(View):
    """Специальный view для получения товара по ID для корзины"""

    def get(self, request, id):
        try:
            product = Product.objects.get(id=id, is_active=True)
            serializer = CartProductSerializer(product)
            return JsonResponse(serializer.data)
        except Product.DoesNotExist:
            return JsonResponse({'error': 'Товар не найден'}, status=404)


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.filter(is_active=True).prefetch_related(
        'images', 'category'
    ).annotate(
        average_rating=Avg('reviews__rate'),
        review_count=Count('reviews')
    )
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'slug'  # ← ВОССТАНАВЛИВАЕМ исходное значение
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

        # Фильтрация по тегам
        tags = self.request.query_params.getlist('tags')
        if tags:
            queryset = queryset.filter(
                producttag__tag_id__in=tags
            ).distinct()

        # Фильтрация по доступности
        available = self.request.query_params.get('available')
        if available == 'true':
            queryset = queryset.filter(purchase_count__gt=0)

        return queryset

    @action(detail=True, methods=['get', 'post'])
    def reviews(self, request, slug=None):
        """Получение и добавление отзывов для товара"""

        print(f"=== PRODUCT REVIEWS DEBUG ===")
        print(f"Request method: {request.method}")
        print(f"Request data: {request.data}")
        print(f"Request content type: {request.content_type}")

        product = self.get_object()
        print(f"Product slug: {slug}")

        if request.method == 'GET':
            # Получение отзывов
            reviews = product.reviews.all()
            serializer = ReviewSerializer(reviews, many=True)
            return Response(serializer.data)

        elif request.method == 'POST':
            print("Processing POST request for review...")
            # Добавление отзыва
            data = request.data.copy()
            data['product'] = product.id
            print(f"Data after adding product: {data}")

            # Если пользователь авторизован - используем его
            if request.user.is_authenticated:
                data['user'] = request.user.id
                print(f"Using authenticated user: {request.user.id}")
            else:
                print("User not authenticated, creating temporary user...")
                # Для неавторизованных - создаем временного пользователя или используем email
                User = get_user_model()
                try:
                    user = User.objects.get(email=data.get('email'))
                    data['user'] = user.id
                    print(f"Found existing user: {user.id}")
                except User.DoesNotExist:
                    print("Creating new temporary user...")
                    # Создаем временного пользователя
                    user = User.objects.create(
                        username=data.get('email', 'anonymous'),
                        email=data.get('email', ''),
                        first_name=data.get('author', 'Anonymous')
                    )
                    data['user'] = user.id
                    print(f"Created new user: {user.id}")

            print(f"Final data for serializer: {data}")
            serializer = ReviewSerializer(data=data, context={'request': request})
            print(f"Serializer valid: {serializer.is_valid()}")
            if not serializer.is_valid():
                print(f"Serializer errors: {serializer.errors}")

            if serializer.is_valid():
                serializer.save()
                # Возвращаем обновленный список отзывов
                updated_reviews = product.reviews.all()
                updated_serializer = ReviewSerializer(updated_reviews, many=True)
                return Response(updated_serializer.data, status=status.HTTP_201_CREATED)

            print(f"Returning 400 with errors: {serializer.errors}")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ProductAttributeValueViewSet(viewsets.ModelViewSet):
    queryset = ProductAttributeValue.objects.all()
    serializer_class = ProductAttributeValueSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        queryset = super().get_queryset()
        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)
