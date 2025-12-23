from django.urls import path
from django.views.generic import TemplateView
from django.http import HttpResponse
from django.conf import settings
import requests


def proxy_media(request, path):
    """Проксирует запросы media на бэкенд"""
    backend_url = f'{settings.BACKEND_API_URL}/media/{path}'
    try:
        response = requests.get(backend_url)
        return HttpResponse(
            response.content,
            content_type=response.headers.get('Content-Type', 'application/octet-stream'),
            status=response.status_code
        )
    except requests.RequestException:
        return HttpResponse(status=502)


urlpatterns = [
    path('media/<path:path>', proxy_media, name='proxy_media'),
    path('', TemplateView.as_view(template_name="frontend/index.html")),
    path('about/', TemplateView.as_view(template_name="frontend/about.html")),
    path('account/', TemplateView.as_view(template_name="frontend/account.html")),
    path('cart/', TemplateView.as_view(template_name="frontend/cart.html")),
    path('catalog/', TemplateView.as_view(template_name="frontend/catalog.html")),
    path('catalog/<int:id>/', TemplateView.as_view(template_name="frontend/catalog.html")),
    path('history-order/', TemplateView.as_view(template_name="frontend/historyorder.html")),
    path('order-detail/<int:id>/', TemplateView.as_view(template_name="frontend/oneorder.html")),
    path('orders/', TemplateView.as_view(template_name="frontend/order.html")),
    path('orders/<int:id>/', TemplateView.as_view(template_name="frontend/order.html")),
    path('payment/<int:id>/', TemplateView.as_view(template_name="frontend/payment.html")),
    path('product/<int:id>/', TemplateView.as_view(template_name="frontend/product.html")),
    path('profile/', TemplateView.as_view(template_name="frontend/profile.html")),
    path('progress-payment/', TemplateView.as_view(template_name="frontend/progressPayment.html")),
    path('sale/', TemplateView.as_view(template_name="frontend/sale.html")),
    path('sign-in/', TemplateView.as_view(template_name="frontend/signIn.html")),
    path('sign-up/', TemplateView.as_view(template_name="frontend/signUp.html")),
]
