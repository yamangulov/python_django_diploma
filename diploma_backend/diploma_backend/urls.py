"""
URL configuration for diploma_backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import routers
from products import views as products_views
from reviews import views as reviews_views
from orders import views as orders_views
from users import views as users_views
from users.views import sign_in, sign_up, sign_out
from core import views as core_views
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_exempt
from django.http import JsonResponse

# View для получения CSRF токена
@ensure_csrf_cookie
def get_csrf_token(request):
    return JsonResponse({'csrfToken': request.META.get('CSRF_COOKIE', '')})

# CSRF exempt версии функций
csrf_exempt_sign_in = csrf_exempt(sign_in)
csrf_exempt_sign_up = csrf_exempt(sign_up)

# Корневое представление
def home(request):
    return JsonResponse({'message': 'Diploma Backend API', 'status': 'running'})

# API Router - минимальная конфигурация
router = routers.DefaultRouter()
router.register(r'products/categories', products_views.CategoryViewSet, basename='products-categories')
router.register(r'products/tags', products_views.TagViewSet, basename='products-tags')
router.register(r'users', users_views.UserViewSet, basename='user')
router.register(r'users/auth', users_views.AuthViewSet, basename='users-auth')
router.register(r'users/profile', users_views.ProfileViewSet, basename='users-profile')

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Заглушки для фронтенда
    path("api/banners/", core_views.get_banners),
    path("api/products/popular/", core_views.get_popular_products),
    path("api/products/limited/", core_views.get_limited_products),
    path("api/categories/", core_views.get_categories),
    path("api/catalog/", core_views.get_catalog),
    path("api/basket/", core_views.basket_view),  # Объединенный endpoint для всех методов корзины
    
    # CSRF токен endpoint
    path("api/csrf/", get_csrf_token),
    
    # Эндпоинты аутентификации - используем CSRF exempt версии
    path("api/sign-in/", csrf_exempt_sign_in),
    path("api/sign-up/", csrf_exempt_sign_up),
    path("api/sign-out/", sign_out),
    
    # Дополнительные эндпоинты для профиля
    path("api/profile/", users_views.ProfileViewSet.as_view({'get': 'profile', 'post': 'update_profile'})),
    path("api/profile/password/", users_views.ProfileViewSet.as_view({'post': 'change_password'})),
    path("api/profile/avatar/", users_views.ProfileViewSet.as_view({'post': 'upload_avatar'})),
    
    # Дополнительные эндпоинты пользователей
    path("api/users/users/profile/", users_views.ProfileViewSet.as_view({'get': 'profile'})),
    path("api/users/users/update_profile/", users_views.ProfileViewSet.as_view({'post': 'update_profile'})),
    path("api/account/", users_views.ProfileViewSet.as_view({'get': 'account'})),
    
    # Каталог и теги
    path("api/tags/", products_views.TagViewSet.as_view({'get': 'list'})),
    
    # Заказы
    path("api/orders/", orders_views.OrderViewSet.as_view({'get': 'list', 'post': 'create'})),
    path("api/order/<int:pk>/", orders_views.OrderViewSet.as_view({'get': 'retrieve', 'post': 'create'})),
    
    # Оплата
    path("api/payment/<int:pk>/", orders_views.OrderViewSet.as_view({'post': 'process_payment'})),
    
    # Продукты
    path("api/product/<int:id>/", products_views.ProductViewSet.as_view({'get': 'retrieve'})),
    path("api/product/<int:id>/reviews/", products_views.ProductViewSet.as_view({'get': 'reviews', 'post': 'reviews'})),
    # СПЕЦИАЛЬНЫЙ ENDPOINT ДЛЯ КОРЗИНЫ
    path("api/products-by-id/<int:id>/", products_views.ProductByIdView.as_view(), name='product-by-id'),
    
    # Продажи
    path("api/sales/", core_views.get_sales),
    
    # DRF URLs
    path('api/', include(router.urls)),
    path('api/auth/', include('rest_framework.urls')),
]

# Media files
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
