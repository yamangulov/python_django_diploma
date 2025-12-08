from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'categories', views.CategoryViewSet)
router.register(r'products', views.ProductViewSet)
router.register(r'attributes', views.ProductAttributeValueViewSet)
router.register(r'tags', views.TagViewSet)  # Добавляем tags router
router.register(r'sales', views.SalesViewSet)  # API для распродаж

urlpatterns = [
    path('', include(router.urls)),
    # СПЕЦИАЛЬНЫЙ ENDPOINT ДЛЯ КОРЗИНЫ (НЕ ТРОГАЕМ ОСНОВНОЙ КАТАЛОГ)
    path('products-by-id/<int:id>/', views.ProductByIdView.as_view(), name='product-by-id'),
]
