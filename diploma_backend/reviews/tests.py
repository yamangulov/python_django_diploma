from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from decimal import Decimal
from products.models import Category, Product
from .models import Review

User = get_user_model()

class ReviewModelTest(TestCase):
    """Тесты модели Review"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            phone='+7(999)123-45-67'
        )
        self.category = Category.objects.create(
            name='Электроника',
            slug='elektronika'
        )
        self.category.save()  # Сохраняем категорию перед созданием товара
        self.product = Product.objects.create(
            name='iPhone 15',
            slug='iphone-15',
            price=Decimal('999.99'),
            category=self.category
        )

    def test_create_review(self):
        """Тест создания отзыва"""
        review = Review.objects.create(
            user=self.user,
            product=self.product,
            rating=5,
            text='Отличный товар!'
        )

        self.assertEqual(review.user, self.user)
        self.assertEqual(review.product, self.product)
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.text, 'Отличный товар!')
        self.assertEqual(str(review), f'Отзыв testuser на iPhone 15')

    def test_unique_review_constraint(self):
        """Тест ограничения уникальности отзыва (один отзыв на товар от пользователя)"""
        Review.objects.create(
            user=self.user,
            product=self.product,
            rating=5,
            text='Первый отзыв'
        )

        # Попытка создать второй отзыв должна вызвать ошибку
        with self.assertRaises(Exception):
            Review.objects.create(
                user=self.user,
                product=self.product,
                rating=4,
                text='Второй отзыв'
            )

    def test_rating_validation(self):
        """Тест валидации рейтинга (1-5)"""
        # Корректный рейтинг
        review = Review.objects.create(
            user=self.user,
            product=self.product,
            rating=3,
            text='Хороший товар'
        )
        self.assertEqual(review.rating, 3)

        # Проверка границ
        review_low = Review.objects.create(
            user=User.objects.create_user('user2', 'user2@example.com', 'pass', phone='+7(999)111-11-11'),
            product=self.product,
            rating=1,
            text='Плохой товар'
        )
        self.assertEqual(review_low.rating, 1)

        review_high = Review.objects.create(
            user=User.objects.create_user('user3', 'user3@example.com', 'pass', phone='+7(999)222-22-22'),
            product=self.product,
            rating=5,
            text='Отличный товар'
        )
        self.assertEqual(review_high.rating, 5)


class ReviewAPITest(APITestCase):
    """Тесты API для отзывов"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            phone='+7(999)123-45-67'
        )
        self.other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='testpass123',
            phone='+7(999)987-65-43'
        )
        self.category = Category.objects.create(
            name='Электроника',
            slug='elektronika'
        )
        self.category.save()  # Сохраняем категорию перед созданием товара
        self.product = Product.objects.create(
            name='iPhone 15',
            slug='iphone-15',
            price=Decimal('999.99'),
            category=self.category
        )
        self.client.force_authenticate(user=self.user)

    def test_get_reviews_list(self):
        """Тест получения списка отзывов"""
        # Создаем отзывы
        review1 = Review.objects.create(
            user=self.user,
            product=self.product,
            rating=5,
            text='Отличный товар!'
        )
        review2 = Review.objects.create(
            user=self.other_user,
            product=self.product,
            rating=4,
            text='Хороший товар'
        )

        url = reverse('reviews-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    def test_create_review_authenticated(self):
        """Тест создания отзыва авторизованным пользователем"""
        url = reverse('reviews-list')
        data = {
            'product': self.product.id,
            'rating': 5,
            'text': 'Отличный товар!'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['rating'], 5)
        self.assertEqual(response.data['text'], 'Отличный товар!')

        # Проверяем, что отзыв создан в БД
        review = Review.objects.get(user=self.user, product=self.product)
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.text, 'Отличный товар!')

    def test_create_review_duplicate(self):
        """Тест запрета создания дубликата отзыва"""
        # Создаем первый отзыв
        Review.objects.create(
            user=self.user,
            product=self.product,
            rating=5,
            text='Первый отзыв'
        )

        # Пытаемся создать второй
        url = reverse('reviews-list')
        data = {
            'product': self.product.id,
            'rating': 4,
            'text': 'Второй отзыв'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_review(self):
        """Тест обновления отзыва"""
        review = Review.objects.create(
            user=self.user,
            product=self.product,
            rating=4,
            text='Хороший товар'
        )

        url = reverse('reviews-detail', kwargs={'pk': review.pk})
        data = {
            'rating': 5,
            'text': 'Отличный товар!'
        }
        response = self.client.patch(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        review.refresh_from_db()
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.text, 'Отличный товар!')

    def test_delete_review(self):
        """Тест удаления отзыва"""
        review = Review.objects.create(
            user=self.user,
            product=self.product,
            rating=5,
            text='Отличный товар!'
        )

        url = reverse('reviews-detail', kwargs={'pk': review.pk})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        # Проверяем, что отзыв удален
        self.assertFalse(Review.objects.filter(pk=review.pk).exists())

    def test_unauthenticated_access(self):
        """Тест доступа без аутентификации"""
        self.client.force_authenticate(user=None)

        # Попытка получить отзывы
        url = reverse('reviews-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
