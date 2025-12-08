from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status

User = get_user_model()

class UserModelTest(TestCase):
    """Тесты модели User"""

    def setUp(self):
        self.user_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'phone': '+7(999)123-45-67',
            'password': 'testpass123'
        }

    def test_create_user(self):
        """Тест создания пользователя"""
        user = User.objects.create_user(**self.user_data)
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.email, 'test@example.com')
        self.assertEqual(user.phone, '+7(999)123-45-67')
        self.assertTrue(user.check_password('testpass123'))

    def test_create_superuser(self):
        """Тест создания суперпользователя"""
        superuser = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='admin123',
            phone='+7(999)999-99-99'
        )
        self.assertTrue(superuser.is_superuser)
        self.assertTrue(superuser.is_staff)

    def test_user_str(self):
        """Тест строкового представления пользователя"""
        user = User.objects.create_user(**self.user_data)
        self.assertEqual(str(user), 'Test User')

    def test_email_as_username(self):
        """Тест использования email как username"""
        user = User.objects.create_user(
            username='test@example.com',
            email='test@example.com',
            password='testpass123'
        )
        self.assertEqual(user.username, 'test@example.com')


class UserAPITest(APITestCase):
    """Тесты API для пользователей"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User',
            phone='+7(999)123-45-67'
        )
        self.client.force_authenticate(user=self.user)

    def test_get_user_profile(self):
        """Тест получения профиля пользователя"""
        url = reverse('user-detail', kwargs={'pk': self.user.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'test@example.com')
        self.assertEqual(response.data['phone'], '+7(999)123-45-67')

    def test_update_user_profile(self):
        """Тест обновления профиля пользователя"""
        url = reverse('user-detail', kwargs={'pk': self.user.pk})
        data = {
            'first_name': 'Updated',
            'last_name': 'Name',
            'phone': '+7(999)987-65-43'
        }
        response = self.client.patch(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Updated')
        self.assertEqual(self.user.phone, '+7(999)987-65-43')

    def test_unauthenticated_access(self):
        """Тест доступа без аутентификации"""
        self.client.force_authenticate(user=None)
        url = reverse('user-list')
        response = self.client.get(url)
