from django.db import models
from django.utils.text import slugify

class Category(models.Model):
    """Категория товаров"""
    name = models.CharField(max_length=200, verbose_name='Название')
    slug = models.SlugField(unique=True, verbose_name='URL-адрес')
    description = models.TextField(blank=True, verbose_name='Описание')
    image = models.ImageField(upload_to='categories/', blank=True, verbose_name='Изображение')
    icon = models.ImageField(upload_to='categories/icons/', blank=True, verbose_name='Иконка')
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='children', 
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
        super().save(*args, **kwargs)  # ✅ КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ!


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


class Tag(models.Model):
    """Тег товара"""
    name = models.CharField(max_length=100, unique=True, verbose_name='Название')
    slug = models.SlugField(unique=True, verbose_name='URL-адрес')
    color = models.CharField(max_length=7, default='#007bff', verbose_name='Цвет')
    is_active = models.BooleanField(default=True, verbose_name='Активен')
    sort_order = models.IntegerField(default=0, verbose_name='Порядок сортировки')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'tags'
        verbose_name = 'Тег'
        verbose_name_plural = 'Теги'
        ordering = ['sort_order', 'name']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class ProductTag(models.Model):
    """Связь товара с тегом"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='Товар')
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE, verbose_name='Тег')
    
    class Meta:
        db_table = 'product_tags'
        verbose_name = 'Тег товара'
        verbose_name_plural = 'Теги товаров'
        unique_together = ['product', 'tag']
    
    def __str__(self):
        return f"{self.product.name} - {self.tag.name}"


class Banner(models.Model):
    """Баннер для главной страницы"""
    title = models.CharField(max_length=200, verbose_name='Заголовок')
    subtitle = models.CharField(max_length=500, blank=True, verbose_name='Подзаголовок')
    description = models.TextField(blank=True, verbose_name='Описание')
    image = models.ImageField(upload_to='banners/', verbose_name='Изображение')
    alt_text = models.CharField(max_length=200, blank=True, verbose_name='Alt текст')
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='Цена')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name='Категория')
    link_url = models.CharField(max_length=500, blank=True, verbose_name='Ссылка')
    is_active = models.BooleanField(default=True, verbose_name='Активен')
    sort_order = models.IntegerField(default=0, verbose_name='Порядок сортировки')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'banners'
        verbose_name = 'Баннер'
        verbose_name_plural = 'Баннеры'
        ordering = ['sort_order', 'created_at']
    
    def __str__(self):
        return self.title


class ShoppingCartItem(models.Model):
    """Элемент корзины покупок"""
    user_session = models.CharField(max_length=255, verbose_name='ID сессии пользователя')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='Товар')
    quantity = models.PositiveIntegerField(default=1, verbose_name='Количество')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        db_table = 'shopping_cart_items'
        verbose_name = 'Элемент корзины'
        verbose_name_plural = 'Элементы корзины'
        unique_together = ['user_session', 'product']
    
    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    
    @property
    def total_price(self):
        return self.quantity * self.product.price
