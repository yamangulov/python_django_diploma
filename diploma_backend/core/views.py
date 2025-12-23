import json
from django.db import models
from django.http import JsonResponse
from django.core.paginator import Paginator
from rest_framework.decorators import api_view
from rest_framework.response import Response
from products.models import Banner, Product, Tag, Category, ShoppingCartItem
from products.serializers import BannerSerializer, ProductSerializer, TagSerializer, MenuCategorySerializer
from orders.models import Order, OrderItem



@api_view(['GET'])
def get_banners(request):
    """Получение баннеров для главной страницы"""
    banners = Banner.objects.filter(is_active=True).order_by('sort_order')
    serializer = BannerSerializer(banners, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def get_popular_products(request):
    """Получение популярных товаров"""
    products = Product.objects.filter(is_active=True).order_by('-purchase_count')[:8]
    serializer = ProductSerializer(products, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def get_limited_products(request):
    """Получение товаров ограниченной коллекции"""
    products = Product.objects.filter(is_active=True, is_limited_edition=True)[:8]
    serializer = ProductSerializer(products, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def get_categories(request):
    """Получение категорий для меню в шапке сайта"""
    
    # Получаем только категории верхнего уровня (без родителя)
    # Подкатегории будут загружены через MenuCategorySerializer
    categories = Category.objects.filter(is_active=True, parent=None).order_by('sort_order')
    serializer = MenuCategorySerializer(categories, many=True)
    return Response(serializer.data)


def _get_basket(request):
    """Внутренняя функция получения корзины (без декоратора)"""

    # Получаем ID сессии пользователя
    user_session = request.session.session_key
    if not user_session:
        # Создаем новую сессию если её нет
        request.session.create()
        user_session = request.session.session_key
    
    # Получаем элементы корзины
    cart_items = ShoppingCartItem.objects.filter(user_session=user_session).select_related('product')
    
    # Возвращаем данные в формате, который ожидает фронт
    basket_data = []
    for item in cart_items:
        basket_data.append({
            'id': item.product.id,
            'title': item.product.name,
            'price': float(item.product.price),
            'quantity': item.quantity,
            'images': [{
                'src': item.product.main_image.image.url if item.product.main_image else '/media/products/product_1.jpg'
            }],
            'count': item.quantity
        })
    
    return JsonResponse(basket_data, safe=False)


@api_view(['GET'])
def get_basket(request):
    """Получение корзины для текущего пользователя"""
    return _get_basket(request)


def _add_to_basket(request):
    """Внутренняя функция добавления в корзину (без декоратора)"""
    
    try:
        # Получаем данные из запроса (DRF совместимость)
        data = request.data
        
        # Обрабатываем разные форматы данных от фронта
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except json.JSONDecodeError:
                return JsonResponse({'error': 'Invalid JSON format'}, status=400)
        
        # Безопасное получение параметров
        product_id = data.get('id') if data else None
        count = data.get('count', 1) if data else 1
        
        if not product_id:
            return JsonResponse({'error': 'Product ID is required'}, status=400)
        
        # Преобразуем ID в int для безопасности
        try:
            product_id = int(product_id)
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Invalid product ID format'}, status=400)
        
        # Получаем ID сессии пользователя
        user_session = request.session.session_key
        if not user_session:
            request.session.create()
            user_session = request.session.session_key
        
        # Проверяем, что товар существует
        try:
            product = Product.objects.get(id=product_id, is_active=True)
        except Product.DoesNotExist:
            return JsonResponse({'error': 'Product not found'}, status=404)
        
        # Добавляем или обновляем товар в корзине
        cart_item, created = ShoppingCartItem.objects.get_or_create(
            user_session=user_session,
            product=product,
            defaults={'quantity': count}
        )
        
        if not created:
            # Товар уже есть в корзине, увеличиваем количество
            cart_item.quantity += count
            cart_item.save()
        
        # Возвращаем обновленную корзину
        basket_items = ShoppingCartItem.objects.filter(user_session=user_session).select_related('product')
        basket_data = []
        for item in basket_items:
            basket_data.append({
                'id': item.product.id,
                'title': item.product.name,
                'price': float(item.product.price),
                'quantity': item.quantity,
                'images': [{
                    'src': item.product.main_image.image.url if item.product.main_image else '/media/products/product_1.jpg'
                }],
                'count': item.quantity
            })
        
        return JsonResponse(basket_data, safe=False)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@api_view(['POST'])
def add_to_basket(request):
    """Добавление товара в корзину"""
    return _add_to_basket(request)


def _remove_from_basket(request):
    """Внутренняя функция удаления из корзины (без декоратора)"""
    
    try:
        # Получаем данные из запроса (DRF совместимость)
        data = request.data
        
        # Обрабатываем разные форматы данных от фронта
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except json.JSONDecodeError:
                return JsonResponse({'error': 'Invalid JSON format'}, status=400)
        
        # Безопасное получение параметров
        product_id = data.get('id') if data else None
        count = data.get('count') if data else None
        
        if not product_id:
            return JsonResponse({'error': 'Product ID is required'}, status=400)
        
        # Преобразуем ID в int для безопасности
        try:
            product_id = int(product_id)
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Invalid product ID format'}, status=400)
        
        # Получаем ID сессии пользователя
        user_session = request.session.session_key
        if not user_session:
            return JsonResponse({'error': 'No session found'}, status=400)
        
        # Ищем товар в корзине
        try:
            cart_item = ShoppingCartItem.objects.get(user_session=user_session, product_id=product_id)
        except ShoppingCartItem.DoesNotExist:
            return JsonResponse({'error': 'Item not found in cart'}, status=404)
        
        # Удаляем товар или уменьшаем количество
        if count is None or count == 'all':
            cart_item.delete()
        else:
            try:
                count = int(count)
                if count >= cart_item.quantity:
                    cart_item.delete()
                else:
                    cart_item.quantity -= count
                    cart_item.save()
            except (ValueError, TypeError):
                return JsonResponse({'error': 'Invalid count format'}, status=400)
        
        # Возвращаем обновленную корзину
        basket_items = ShoppingCartItem.objects.filter(user_session=user_session).select_related('product')
        basket_data = []
        for item in basket_items:
            basket_data.append({
                'id': item.product.id,
                'title': item.product.name,
                'price': float(item.product.price),
                'quantity': item.quantity,
                'images': [{
                    'src': item.product.main_image.image.url if item.product.main_image else '/media/products/product_1.jpg'
                }],
                'count': item.quantity
            })
        
        return JsonResponse(basket_data, safe=False)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@api_view(['DELETE'])
def remove_from_basket(request):
    """Удаление товара из корзины"""
    return _remove_from_basket(request)


@api_view(['GET', 'POST', 'DELETE'])
def basket_view(request):
    """Объединенная функция для всех операций с корзиной"""
    if request.method == 'GET':
        return _get_basket(request)
    elif request.method == 'POST':
        return _add_to_basket(request)
    elif request.method == 'DELETE':
        return _remove_from_basket(request)
    else:
        return JsonResponse({'error': 'Method not allowed'}, status=405)


@api_view(['POST'])
def sign_out(request):
    """Выход пользователя"""
    return JsonResponse({'message': 'Используйте /api/sign-out/ из users views'}, status=501)


@api_view(['GET'])
def get_sales(request):
    """Получение данных о продажах"""
    # Получаем товары со скидками (где есть old_price и old_price > price)
    products = Product.objects.filter(
        is_active=True,
        old_price__isnull=False
    ).exclude(
        old_price__lte=models.F('price')
    ).order_by('-created_at')

    # Пагинация
    current_page = int(request.GET.get('currentPage', 1))
    limit = 20  # товаров на странице
    paginator = Paginator(products, limit)
    page_obj = paginator.get_page(current_page)

    # Сериализация
    serializer = ProductSerializer(page_obj.object_list, many=True)

    # Модифицируем данные для фронтенда: price = old_price, salePrice = price
    items = serializer.data
    for item in items:
        if item.get('old_price'):
            # Сохраняем оригинальную цену как salePrice
            item['salePrice'] = float(item['price'])
            # Зачеркнутую цену (старую) как price
            item['price'] = float(item['old_price'])

    return JsonResponse({
        'currentPage': page_obj.number,
        'lastPage': paginator.num_pages,
        'totalItems': paginator.count,
        'items': items
    })



@api_view(['GET', 'POST'])
def get_catalog(request):
    """Получение каталога товаров с фильтрацией и пагинацией"""

    # Получаем параметры из запроса
    # Поддержка формата filter[key]=value от axios
    filter_data = {}
    for key in request.GET:
        if key.startswith('filter[') and key.endswith(']'):
            field = key[7:-1]  # извлекаем имя поля между filter[ и ]
            value = request.GET.get(key)
            # Преобразуем строковые значения в правильные типы
            if value == 'true':
                value = True
            elif value == 'false':
                value = False
            elif value.isdigit():
                value = int(value)
            else:
                try:
                    value = float(value)
                except ValueError:
                    pass
            filter_data[field] = value
    
    # Также поддержка JSON формата (для обратной совместимости)
    if not filter_data:
        filter_json = request.GET.get('filter', '{}')
        if isinstance(filter_json, str):
            import json
            try:
                filter_data = json.loads(filter_json)
            except:
                filter_data = {}
    
    current_page = int(request.GET.get('currentPage', 1))
    category = request.GET.get('category')
    sort = request.GET.get('sort')
    sort_type = request.GET.get('sortType', 'inc')
    tags = request.GET.getlist('tags', [])
    limit = int(request.GET.get('limit', 20))
    
    # Базовый queryset
    queryset = Product.objects.filter(is_active=True)
    
    # Фильтрация по категории
    if category:
        try:
            queryset = queryset.filter(category_id=category)
        except:
            pass
    
    # Фильтрация по цене
    min_price = filter_data.get('minPrice', 0)
    max_price = filter_data.get('maxPrice', 50000)
    queryset = queryset.filter(price__gte=min_price, price__lte=max_price)
    
    # Фильтрация по названию
    name = filter_data.get('name', '')
    if name:
        queryset = queryset.filter(name__icontains=name)
    
    # Фильтрация по доступности (available = товар в наличии)
    # Не фильтруем по умолчанию - показываем все активные товары
    available = filter_data.get('available', False)
    if available:
        # Товар считается "в наличии" если is_active=True (уже отфильтровано выше)
        # Можно добавить дополнительную логику, например поле stock_quantity > 0
        pass
    
    # Фильтрация по бесплатной доставке
    free_delivery = filter_data.get('freeDelivery', False)
    if free_delivery:
        # Поле free_delivery не существует в модели Product, пропускаем
        pass
    
    # Фильтрация по тегам
    if tags:
        queryset = queryset.filter(producttag__tag_id__in=tags).distinct()
    
    # Сортировка
    if sort == 'price':
        if sort_type == 'inc':
            queryset = queryset.order_by('price')
        else:
            queryset = queryset.order_by('-price')
    elif sort == 'rating':
        if sort_type == 'inc':
            queryset = queryset.order_by('average_rating')
        else:
            queryset = queryset.order_by('-average_rating')
    else:
        queryset = queryset.order_by('-purchase_count', 'name')
    
    # Пагинация
    paginator = Paginator(queryset, limit)
    page_obj = paginator.get_page(current_page)
    
    # Сериализация данных
    serializer = ProductSerializer(page_obj.object_list, many=True)
    
    return JsonResponse({
        'currentPage': page_obj.number,
        'lastPage': paginator.num_pages,
        'totalItems': paginator.count,
        'items': serializer.data
    })
