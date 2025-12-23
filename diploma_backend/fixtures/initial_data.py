import os
import django
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from products.models import Category, Product, ProductImage, ProductAttribute, ProductAttributeValue
from orders.models import Order, OrderItem, Payment
from reviews.models import Review
from decimal import Decimal
from faker import Faker
import random

fake = Faker('ru_RU')
User = get_user_model()

class Command(BaseCommand):
    help = 'Создание тестовых данных для интернет-магазина'

    def handle(self, *args, **options):
        self.stdout.write('Начинаем создание тестовых данных...')

        # Создаем администратора
        self.create_admin_user()

        # Создаем пользователей
        users = self.create_users()

        # Создаем категории
        categories = self.create_categories()

        # Создаем товары
        products = self.create_products(categories)

        # Создаем заказы
        orders = self.create_orders(users, products)

        # Создаем отзывы
        self.create_reviews(users, products)

        self.stdout.write(
            self.style.SUCCESS('Тестовые данные успешно созданы!')
        )

    def create_admin_user(self):
        """Создание администратора"""
        if not User.objects.filter(username='admin').exists():
            admin = User.objects.create_superuser(
                username='admin',
                email='admin@example.com',
                password='admin123',
                first_name='Админ',
                last_name='Иванов',
                phone='+7(999)123-45-67'
            )
            self.stdout.write(f'Создан администратор: {admin.username}')

    def create_users(self):
        """Создание тестовых пользователей"""
        users = []

        # Создаем нескольких пользователей
        for i in range(10):
            username = f'user{i+1}'
            if not User.objects.filter(username=username).exists():
                user = User.objects.create_user(
                    username=username,
                    email=f'user{i+1}@example.com',
                    password='123456',
                    first_name=fake.first_name(),
                    last_name=fake.last_name(),
                    phone=fake.phone_number()
                )
                users.append(user)
                self.stdout.write(f'Создан пользователь: {username}')

        return users

    def create_categories(self):
        """Создание категорий товаров"""
        categories_data = [
            {
                'name': 'Электроника',
                'slug': 'elektronika',
                'description': 'Электронные устройства и гаджеты',
                'sort_order': 1
            },
            {
                'name': 'Компьютеры',
                'slug': 'kompyutery',
                'description': 'Настольные компьютеры и ноутбуки',
                'sort_order': 2
            },
            {
                'name': 'Смартфоны',
                'slug': 'smartfony',
                'description': 'Мобильные телефоны и аксессуары',
                'sort_order': 3
            },
            {
                'name': 'Бытовая техника',
                'slug': 'bytovaya-tehnika',
                'description': 'Техника для дома и кухни',
                'sort_order': 4
            }
        ]

        categories = []
        for cat_data in categories_data:
            category, created = Category.objects.get_or_create(
                slug=cat_data['slug'],
                defaults=cat_data
            )
            categories.append(category)
            if created:
                self.stdout.write(f'Создана категория: {category.name}')

        return categories

    def create_products(self, categories):
        """Создание тестовых товаров"""
        products = []

        # Создаем товары для каждой категории
        for category in categories:
            for i in range(5):
                product_name = f"{category.name} товар {i+1}"
                product_slug = f"{category.slug}-tov-{i+1}"

                product, created = Product.objects.get_or_create(
                    slug=product_slug,
                    defaults={
                        'name': product_name,
                        'description': f'Описание товара {product_name}',
                        'short_description': f'Краткое описание {product_name}',
                        'price': Decimal(random.uniform(1000, 50000)),
                        'old_price': Decimal(random.uniform(1500, 60000)),
                        'category': category,
                        'manufacturer': fake.company(),
                        'is_limited_edition': random.choice([True, False]),
                        'purchase_count': random.randint(0, 100)
                    }
                )

                if created:
                    # Создаем изображение товара
                    image = ProductImage.objects.create(
                        product=product,
                        image=f'products/product_{i+1}.jpg',
                        alt_text=product_name,
                        is_main=True
                    )

                    products.append(product)
                    self.stdout.write(f'Создан товар: {product.name}')

        return products

    def create_orders(self, users, products):
        """Создание тестовых заказов"""
        orders = []

        for user in users[:5]:  # Создаем заказы для первых 5 пользователей
            order = Order.objects.create(
                user=user,
                email=user.email,
                phone=user.phone,
                first_name=user.first_name,
                last_name=user.last_name,
                city=fake.city(),
                address=fake.address(),
                delivery_method=random.choice(['standard', 'express']),
                payment_method=random.choice(['card', 'random_account']),
                total_amount=Decimal(random.uniform(1000, 10000)),
                comment=fake.text(max_nb_chars=200)
            )

            # Добавляем позиции в заказ
            for _ in range(random.randint(1, 3)):
                product = random.choice(products)
                quantity = random.randint(1, 3)

                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    price=product.price
                )

            orders.append(order)
            self.stdout.write(f'Создан заказ #{order.id} для {user.username}')

        return orders

    def create_reviews(self, users, products):
        """Создание тестовых отзывов"""
        for user in users[:3]:  # Первые 3 пользователя оставляют отзывы
            for product in random.sample(products, 3):  # По 3 товара каждый
                if not Review.objects.filter(user=user, product=product).exists():
                    review = Review.objects.create(
                        user=user,
                        product=product,
                        rating=random.randint(1, 5),
                        text=fake.text(max_nb_chars=500)
                    )
                    self.stdout.write(f'Создан отзыв пользователя {user.username} на товар {product.name}')
