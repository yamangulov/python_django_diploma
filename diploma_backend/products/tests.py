from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from decimal import Decimal
from .models import Category, Product, ProductImage, ProductAttribute, ProductAttributeValue

User = get_user_model()

class CategoryModelTest(TestCase):
    """Тесты модели Category"""

    def setUp(self):
        self.category_data = {
            'name': 'Электроника',
            'slug': 'elektronika',
            'description': 'Электронные устройства',
            'sort_order': 1
        }

    def test_create_category(self):
        """Тест создания категории"""
        category = Category.objects.create(**self.category_data)
        self.assertEqual(category.name, 'Электроника')
        self.assertEqual(category.slug, 'elektronika')
        self.assertEqual(str(category), 'Электроника')

    def test_slug_generation(self):
        """Тест автоматической генерации slug"""
        category = Category.objects.create(name='Тестовая категория')
        self.assertIsNotNone(category.slug)  # Category генерирует slug автоматически

    def test_parent_child_relationship(self):
        """Тест связи родитель-ребенок"""
        parent = Category.objects.create(name='Родительская', slug='parent')
        child = Category.objects.create(name='Дочерняя', slug='child', parent=parent)

        self.assertEqual(child.parent, parent)
        self.assertIn(child, parent.children.all())


class ProductModelTest(TestCase):
    """Тесты модели Product"""

    def setUp(self):
        self.category = Category.objects.create(
            name='Электроника',
            slug='elektronika'
        )
        self.category.save()  # Сохраняем категорию перед созданием товара
        self.product_data = {
            'name': 'iPhone 15',
            'slug': 'iphone-15',
            'description': 'Новый iPhone 15',
            'short_description': 'Премиальный смартфон',
            'price': Decimal('999.99'),
            'old_price': Decimal('1099.99'),
            'category': self.category,
            'manufacturer': 'Apple',
            'is_active': True,
            'purchase_count': 10
        }

    def test_create_product(self):
        """Тест создания товара"""
        product = Product.objects.create(**self.product_data)
        self.assertEqual(product.name, 'iPhone 15')
        self.assertEqual(product.price, Decimal('999.99'))
        self.assertEqual(product.category, self.category)
        self.assertEqual(str(product), 'iPhone 15')

    def test_slug_generation(self):
        """Тест автоматической генерации slug"""
        product = Product.objects.create(
            name='Тестовый товар',
            category=self.category,
            price=Decimal('100.00')
        )
        self.assertIsNotNone(product.slug)  # Product генерирует slug автоматически

    def test_main_image_property(self):
        """Тест свойства main_image"""
        product = Product.objects.create(**self.product_data)

        # Без изображений
        self.assertIsNone(product.main_image)

        # С изображениями
        image1 = ProductImage.objects.create(
            product=product,
            image='test1.jpg',
            alt_text='Test image 1',
            is_main=False
        )
        image2 = ProductImage.objects.create(
            product=product,
            image='test2.jpg',
            alt_text='Test image 2',
            is_main=True
        )

        self.assertEqual(product.main_image, image2)


class ProductAPITest(APITestCase):
    """Тесты API для товаров"""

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
            description='Новый iPhone 15',
            price=Decimal('999.99'),
            category=self.category,
            manufacturer='Apple'
        )
        self.client.force_authenticate(user=self.user)

    def test_get_categories_list(self):
        """Тест получения списка категорий"""
        url = reverse('products-categories-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], 'Электроника')

    def test_get_products_list(self):
        """Тест получения списка товаров"""
        url = reverse('products-products-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], 'iPhone 15')

    def test_get_product_detail(self):
        """Тест получения детальной информации о товаре"""
        url = reverse('products-products-detail', kwargs={'slug': self.product.slug})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'iPhone 15')
        self.assertEqual(response.data['price'], '999.99')

    def test_filter_products_by_category(self):
        """Тест фильтрации товаров по категории"""
        url = reverse('products-products-list')
        response = self.client.get(url, {'category': self.category.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_search_products(self):
        """Тест поиска товаров"""
        url = reverse('products-products-list')
        response = self.client.get(url, {'search': 'iPhone'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

        response = self.client.get(url, {'search': 'nonexistent'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_price_filtering(self):
        """Тест фильтрации по цене"""
        url = reverse('products-products-list')

        # Фильтр по минимальной цене
        response = self.client.get(url, {'min_price': '500'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

        # Фильтр по максимальной цене
        response = self.client.get(url, {'max_price': '500'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_add_to_cart(self):
        """Тест добавления товара в корзину"""
        url = reverse('order-basket')
        response = self.client.post(url, {'id': self.product.id, 'count': 2})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)  # Товар добавлен в корзину


class ReviewAPITest(APITestCase):
    """Тесты API для отзывов"""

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
            description='Новый iPhone 15',
            price=Decimal('999.99'),
            category=self.category,
            manufacturer='Apple'
        )
        self.client.force_authenticate(user=self.user)

    def test_create_review(self):
        """Тест создания отзыва"""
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

    def test_duplicate_review(self):
        """Тест запрета повторного отзыва"""
        # Создаем первый отзыв
        from reviews.models import Review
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
