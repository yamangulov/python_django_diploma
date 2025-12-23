from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Category, Product, ProductImage, ProductAttribute, 
    ProductAttributeValue, Tag, ProductTag, Banner, ShoppingCartItem
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ('image', 'alt_text', 'is_main', 'sort_order')


class ProductAttributeValueInline(admin.TabularInline):
    model = ProductAttributeValue
    extra = 1
    fields = ('attribute', 'value')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'is_active', 'sort_order', 'created_at')
    list_filter = ('is_active', 'parent')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('is_active', 'sort_order')
    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'slug', 'description', 'parent')
        }),
        ('Изображения', {
            'fields': ('image', 'icon')
        }),
        ('Настройки', {
            'fields': ('is_active', 'sort_order')
        }),
    )
    
    def delete_model(self, request, obj):
        """Мягкое удаление - деактивация вместо удаления"""
        obj.is_active = False
        obj.save()
    
    def delete_queryset(self, request, queryset):
        """Мягкое удаление для массовых операций"""
        queryset.update(is_active=False)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'old_price', 'is_active', 
                    'is_limited_edition', 'purchase_count', 'sort_order')
    list_filter = ('is_active', 'is_limited_edition', 'category', 'manufacturer')
    search_fields = ('name', 'description', 'manufacturer')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('is_active', 'is_limited_edition', 'sort_order')
    inlines = [ProductImageInline, ProductAttributeValueInline]
    readonly_fields = ('purchase_count', 'created_at', 'updated_at')
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'slug', 'category', 'manufacturer')
        }),
        ('Описание', {
            'fields': ('short_description', 'description')
        }),
        ('Цены', {
            'fields': ('price', 'old_price')
        }),
        ('Настройки', {
            'fields': ('is_active', 'is_limited_edition', 'sort_order')
        }),
        ('Статистика', {
            'fields': ('purchase_count', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def delete_model(self, request, obj):
        """Мягкое удаление - деактивация вместо удаления"""
        obj.is_active = False
        obj.save()
    
    def delete_queryset(self, request, queryset):
        """Мягкое удаление для массовых операций"""
        queryset.update(is_active=False)


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ('product', 'image_preview', 'alt_text', 'is_main', 'sort_order')
    list_filter = ('is_main', 'product__category')
    search_fields = ('product__name', 'alt_text')
    list_editable = ('is_main', 'sort_order')
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" />', obj.image.url)
        return '-'
    image_preview.short_description = 'Превью'


@admin.register(ProductAttribute)
class ProductAttributeAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'input_type', 'is_filterable', 'sort_order')
    list_filter = ('category', 'input_type', 'is_filterable')
    search_fields = ('name',)
    list_editable = ('is_filterable', 'sort_order')


@admin.register(ProductAttributeValue)
class ProductAttributeValueAdmin(admin.ModelAdmin):
    list_display = ('product', 'attribute', 'value')
    list_filter = ('attribute', 'product__category')
    search_fields = ('product__name', 'value')


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'color_preview', 'is_active', 'sort_order')
    list_filter = ('is_active',)
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('is_active', 'sort_order')
    
    def color_preview(self, obj):
        return format_html(
            '<div style="width: 30px; height: 20px; background-color: {};"></div>', 
            obj.color
        )
    color_preview.short_description = 'Цвет'


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'is_active', 'sort_order', 'created_at')
    list_filter = ('is_active', 'category')
    search_fields = ('title', 'subtitle', 'description')
    list_editable = ('is_active', 'sort_order')
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'subtitle', 'description', 'category')
        }),
        ('Изображение', {
            'fields': ('image', 'alt_text')
        }),
        ('Дополнительно', {
            'fields': ('price', 'link_url')
        }),
        ('Настройки', {
            'fields': ('is_active', 'sort_order')
        }),
    )


@admin.register(ShoppingCartItem)
class ShoppingCartItemAdmin(admin.ModelAdmin):
    list_display = ('user_session', 'product', 'quantity', 'total_price', 'created_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('user_session', 'product__name')
    readonly_fields = ('created_at', 'updated_at')
