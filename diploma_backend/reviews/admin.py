from django.contrib import admin
from django.utils.html import format_html
from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rate_stars', 'text_preview', 'created_at')
    list_filter = ('rate', 'created_at', 'product__category')
    search_fields = ('product__name', 'user__username', 'user__email', 'text')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('product', 'user', 'rate')
        }),
        ('Отзыв', {
            'fields': ('text',)
        }),
        ('Дата создания', {
            'fields': ('created_at',)
        }),
    )
    
    def rate_stars(self, obj):
        """Отображение рейтинга звездами"""
        stars = '⭐' * obj.rate
        return format_html('<span style="font-size: 16px;">{}</span> ({})', stars, obj.rate)
    rate_stars.short_description = 'Рейтинг'
    
    def text_preview(self, obj):
        """Предпросмотр текста отзыва"""
        if len(obj.text) > 100:
            return obj.text[:100] + '...'
        return obj.text
    text_preview.short_description = 'Текст отзыва'
