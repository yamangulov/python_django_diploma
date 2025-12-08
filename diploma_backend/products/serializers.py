from rest_framework import serializers
from .models import Category, Product, ProductImage, ProductAttribute, ProductAttributeValue, Tag, Banner, \
    ShoppingCartItem
from reviews.serializers import ReviewSerializer


class ProductImageSerializer(serializers.ModelSerializer):
    src = serializers.ImageField(source='image')
    alt = serializers.CharField(source='alt_text')

    class Meta:
        model = ProductImage
        fields = ['id', 'src', 'alt', 'is_main']


class ProductAttributeValueSerializer(serializers.ModelSerializer):
    attribute_name = serializers.CharField(source='attribute.name', read_only=True)

    class Meta:
        model = ProductAttributeValue
        fields = ['id', 'attribute', 'attribute_name', 'value']


class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    attributes = ProductAttributeValueSerializer(many=True, read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    title = serializers.CharField(source='name', read_only=True)
    main_image_url = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    reviews = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            'id', 'title', 'slug', 'description', 'short_description',
            'price', 'old_price', 'category', 'category_name', 'manufacturer',
            'is_active', 'is_limited_edition', 'sort_order', 'purchase_count',
            'created_at', 'updated_at', 'images', 'attributes',
            'main_image_url', 'review_count', 'average_rating', 'reviews'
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
            return sum(review.rate for review in reviews) / len(reviews)
        return 0

    def get_reviews(self, obj):
        """Возвращает список отзывов для товара"""
        reviews = obj.reviews.all()
        return ReviewSerializer(reviews, many=True, read_only=True).data

    def to_representation(self, instance):
        """Добавляет плейсхолдер изображения для товаров без картинок"""
        data = super().to_representation(instance)
        if not data['images']:
            data['images'] = [{
                'id': 0,
                'src': '/media/products/product_1.jpg',
                'alt': data.get('title', 'Product'),
                'is_main': True
            }]
        return data


class CategorySerializer(serializers.ModelSerializer):
    products_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'image', 'icon',
                  'parent', 'is_active', 'sort_order', 'products_count']

    def get_products_count(self, obj):
        return obj.product_set.filter(is_active=True).count()


class MenuCategorySerializer(serializers.ModelSerializer):
    """Специальный сериализатор для меню категорий в шапке сайта"""
    title = serializers.CharField(source='name')
    image = serializers.SerializerMethodField()
    subcategories = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'title', 'image', 'subcategories']

    def get_image(self, obj):
        """Возвращает изображение в формате {src, alt} для фронтенда"""
        if obj.icon:
            return {
                'src': obj.icon.url,
                'alt': obj.name
            }
        return None

    def get_subcategories(self, obj):
        """Возвращает подкатегории (только 1 уровень вложенности)"""
        children = obj.children.filter(is_active=True).order_by('sort_order')
        if children.exists():
            return [{
                'id': child.id,
                'title': child.name,
                'image': {
                    'src': child.icon.url,
                    'alt': child.name
                } if child.icon else None
            } for child in children]
        return []


class ProductAttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductAttribute
        fields = ['id', 'name', 'input_type', 'is_filterable', 'sort_order']


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id', 'name', 'slug', 'color', 'is_active', 'sort_order', 'created_at']


class BannerSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Banner
        fields = ['id', 'title', 'subtitle', 'description', 'image', 'alt_text',
                  'price', 'category', 'category_name', 'link_url', 'is_active',
                  'sort_order', 'created_at']


class ShoppingCartItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    total_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = ShoppingCartItem
        fields = ['id', 'user_session', 'product', 'quantity', 'created_at', 'updated_at', 'total_price']


class CatalogSerializer(serializers.ModelSerializer):
    """Сериализатор для каталога товаров"""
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
            return sum(review.rate for review in reviews) / len(reviews)


class CartProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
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
            'created_at', 'updated_at', 'images',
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
            return sum(review.rate for review in reviews) / len(reviews)
        return 0
