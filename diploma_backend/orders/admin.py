from django.contrib import admin
from django.utils.html import format_html
from .models import Order, OrderItem, Payment


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ('product', 'quantity', 'price', 'total_price')
    readonly_fields = ('total_price',)
    
    def total_price(self, obj):
        return f"{obj.total_price} ₽"
    total_price.short_description = 'Сумма'


class PaymentInline(admin.StackedInline):
    model = Payment
    extra = 0
    fields = ('card_number', 'account_number', 'status', 'error_message', 'processed_at')
    readonly_fields = ('processed_at',)
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user_info', 'email', 'phone', 'total_with_delivery', 
                    'payment_method', 'delivery_method', 'status_badge', 'created_at')
    list_filter = ('status', 'payment_method', 'delivery_method', 'created_at')
    search_fields = ('email', 'phone', 'first_name', 'last_name', 'city')
    readonly_fields = ('created_at', 'total_amount', 'delivery_cost')
    inlines = [OrderItemInline, PaymentInline]
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Информация о заказчике', {
            'fields': ('user', 'email', 'phone', 'first_name', 'last_name')
        }),
        ('Адрес доставки', {
            'fields': ('city', 'address')
        }),
        ('Параметры заказа', {
            'fields': ('delivery_method', 'payment_method', 'total_amount', 
                      'delivery_cost', 'comment')
        }),
        ('Статус', {
            'fields': ('status', 'created_at')
        }),
    )
    
    def user_info(self, obj):
        if obj.user:
            return f"{obj.user.username} (ID: {obj.user.id})"
        return f"{obj.first_name} {obj.last_name}"
    user_info.short_description = 'Пользователь'
    
    def total_with_delivery(self, obj):
        total = obj.total_amount + obj.delivery_cost
        return format_html('<strong>{} ₽</strong>', total)
    total_with_delivery.short_description = 'Итого с доставкой'
    
    def status_badge(self, obj):
        colors = {
            'pending': '#ffc107',
            'paid': '#28a745',
            'processing': '#17a2b8',
            'shipped': '#007bff',
            'delivered': '#28a745',
            'cancelled': '#dc3545',
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Статус'
    
    def delete_model(self, request, obj):
        """Мягкое удаление - отмена заказа вместо удаления"""
        obj.status = 'cancelled'
        obj.save()
    
    def delete_queryset(self, request, queryset):
        """Мягкое удаление для массовых операций"""
        queryset.update(status='cancelled')


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'product', 'quantity', 'price', 'total_price_display')
    list_filter = ('order__status', 'order__created_at')
    search_fields = ('order__id', 'product__name')
    readonly_fields = ('total_price',)
    
    def total_price_display(self, obj):
        return f"{obj.total_price} ₽"
    total_price_display.short_description = 'Сумма'


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('order', 'payment_type', 'status_badge', 'processed_at')
    list_filter = ('status', 'processed_at')
    search_fields = ('order__id', 'order__email', 'card_number', 'account_number')
    readonly_fields = ('processed_at',)
    
    fieldsets = (
        ('Заказ', {
            'fields': ('order',)
        }),
        ('Платежные данные', {
            'fields': ('card_number', 'account_number')
        }),
        ('Статус оплаты', {
            'fields': ('status', 'error_message', 'processed_at')
        }),
    )
    
    def payment_type(self, obj):
        if obj.card_number:
            return f"Карта: ****{obj.card_number[-4:]}"
        elif obj.account_number:
            return f"Счет: ****{obj.account_number[-4:]}"
        return "Не указано"
    payment_type.short_description = 'Способ оплаты'
    
    def status_badge(self, obj):
        colors = {
            'pending': '#ffc107',
            'success': '#28a745',
            'failed': '#dc3545',
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Статус'
