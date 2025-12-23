from rest_framework import serializers
from .models import Order, OrderItem, Payment
from products.models import Product

class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_image = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_name', 'quantity', 'price', 'total_price', 'product_image']

    def get_total_price(self, obj):
        return obj.total_price

    def get_product_image(self, obj):
        if obj.product.main_image:
            return obj.product.main_image.image.url
        return None

class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'status', 'card_number', 'account_number', 'error_message', 'processed_at']
        read_only_fields = ['status', 'error_message', 'processed_at']

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    payment = PaymentSerializer(read_only=True)
    created_at = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            'id', 'user', 'email', 'phone', 'first_name', 'last_name',
            'city', 'address', 'delivery_method', 'payment_method',
            'total_amount', 'delivery_cost', 'comment', 'status',
            'created_at', 'items', 'payment'
        ]
        read_only_fields = ['user', 'total_amount', 'delivery_cost', 'status']
    
    def get_created_at(self, obj):
        """Форматирование даты в удобочитаемый формат"""
        return obj.created_at.strftime('%d.%m.%Y %H:%M')

class CreateOrderSerializer(serializers.Serializer):
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=20)
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    city = serializers.CharField(max_length=100)
    address = serializers.CharField(max_length=200)
    delivery_method = serializers.ChoiceField(choices=Order.DELIVERY_METHOD_CHOICES)
    payment_method = serializers.ChoiceField(choices=Order.PAYMENT_METHOD_CHOICES)
    comment = serializers.CharField(required=False, allow_blank=True)

class CartItemSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)

    def validate_product_id(self, value):
        try:
            product = Product.objects.get(id=value, is_active=True)
            return value
        except Product.DoesNotExist:
            raise serializers.ValidationError("Товар не найден или не активен")

class PaymentProcessSerializer(serializers.Serializer):
    payment_method = serializers.ChoiceField(choices=Order.PAYMENT_METHOD_CHOICES)
    card_number = serializers.CharField(required=False, allow_blank=True, max_length=16)
