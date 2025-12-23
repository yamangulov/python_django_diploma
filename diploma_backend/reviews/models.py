from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class Review(models.Model):
    """Отзыв на товар"""
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, 
                               related_name='reviews', verbose_name='Товар')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Пользователь')
    rate = models.PositiveIntegerField(choices=[(i, str(i)) for i in range(1, 6)], 
                                      verbose_name='Рейтинг')
    text = models.TextField(verbose_name='Текст отзыва')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    
    class Meta:
        db_table = 'reviews'
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Отзыв {self.user.username} на {self.product.name}"
