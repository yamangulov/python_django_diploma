from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth import authenticate
from django.http import JsonResponse
from .models import User
from .serializers import (
    UserSerializer, UserRegistrationSerializer, 
    UserLoginSerializer, ProfileUpdateSerializer
)

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        # Пользователи могут видеть только свой профиль
        if self.action == 'list':
            return User.objects.filter(id=self.request.user.id)
        return User.objects.all()
    
    def get_serializer_class(self):
        if self.action in ['update', 'partial_update']:
            return ProfileUpdateSerializer
        return UserSerializer

class AuthViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]
    
    @action(detail=False, methods=['post'])
    def login(self, request):
        serializer = UserLoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            return Response({
                'data': {
                    'user': UserSerializer(user).data
                },
                'status': 'success'
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def register(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                'data': {
                    'user': UserSerializer(user).data
                },
                'status': 'success'
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def logout(self, request):
        return Response({'success': True})


class ProfileViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def profile(self, request):
        """Получить профиль текущего пользователя в формате для profile.js"""
        user = request.user
        
        # Возвращаем формат, который ожидает фронтенд
        return Response({
            'fullName': f'{user.first_name} {user.last_name}'.strip(),
            'avatar': {
                'src': user.avatar.url if user.avatar else None,
                'alt': f'{user.first_name} {user.last_name}'.strip()
            } if user.avatar else None,
            'phone': user.phone or '',
            'email': user.email or ''
        })
    
    @action(detail=False, methods=['get'])
    def account(self, request):
        """Получить данные для страницы личного кабинета (account.html)"""
        from orders.models import Order
        
        user = request.user
        
        # Получаем последний заказ (не pending)
        last_order = Order.objects.filter(
            user=user
        ).exclude(status='pending').order_by('-created_at').first()
        
        # Формируем данные заказа, если он есть
        orders_data = []
        if last_order:
            orders_data.append({
                'id': last_order.id,
                'createdAt': last_order.created_at.strftime('%Y-%m-%d %H:%M') if last_order.created_at else '',
                'deliveryType': last_order.delivery_method,
                'paymentType': last_order.payment_method,
                'totalCost': float(last_order.total_amount),
                'status': last_order.status
            })
        
        # Формируем ответ в формате, который ожидает фронтенд
        return Response({
            'firstname': user.first_name or '',
            'secondname': '',  # В модели User нет отчества
            'surname': user.last_name or '',
            'avatar': {
                'src': user.avatar.url if user.avatar else '/static/frontend/assets/img/content/home/card.jpg',
                'alt': f'{user.first_name} {user.last_name}'
            },
            'orders': orders_data
        })
    
    @action(detail=False, methods=['post'])
    def update_profile(self, request):
        """Обновить профиль текущего пользователя - принимает формат от profile.js"""
        user = request.user
        
        # Фронтенд отправляет: {fullName, avatar, phone, email}
        full_name = request.data.get('fullName', '').strip()
        phone = request.data.get('phone', '').strip()
        email = request.data.get('email', '').strip()
        
        # Разбиваем fullName на first_name и last_name
        name_parts = full_name.split(' ', 1)
        first_name = name_parts[0] if name_parts else ''
        last_name = name_parts[1] if len(name_parts) > 1 else ''
        
        # Валидация
        if not email:
            return Response({'error': 'Email обязателен'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Проверка уникальности email
        if User.objects.filter(email=email).exclude(id=user.id).exists():
            return Response({'error': 'Этот email уже используется'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Проверка уникальности телефона
        if phone and User.objects.filter(phone=phone).exclude(id=user.id).exists():
            return Response({'error': 'Этот телефон уже используется'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Обновляем данные
        user.first_name = first_name
        user.last_name = last_name
        user.phone = phone
        user.email = email
        user.save()
        
        # Возвращаем обновленные данные в формате фронтенда
        return Response({
            'fullName': f'{user.first_name} {user.last_name}'.strip(),
            'avatar': {
                'src': user.avatar.url if user.avatar else None,
                'alt': f'{user.first_name} {user.last_name}'.strip()
            } if user.avatar else None,
            'phone': user.phone or '',
            'email': user.email or ''
        })

    @action(detail=False, methods=['post'])
    def change_password(self, request):
        """Сменить пароль пользователя"""
        current_password = request.data.get('passwordCurrent', '').strip()
        new_password = request.data.get('password', '').strip()

        print(f"DEBUG: current_password='{current_password}', new_password='{new_password}'")
        print(f"DEBUG: user={request.user}, is_authenticated={request.user.is_authenticated}")

        if not current_password or not new_password:
            print("DEBUG: Missing password fields")
            return Response({'error': 'Не указан текущий или новый пароль'}, status=status.HTTP_400_BAD_REQUEST)

        if not request.user.check_password(current_password):
            print("DEBUG: Wrong current password")
            return Response({'error': 'Неверный текущий пароль'}, status=status.HTTP_400_BAD_REQUEST)

        print("DEBUG: Setting new password")
        request.user.set_password(new_password)
        request.user.save()
        print("DEBUG: Password changed successfully")
        return Response({'success': True})

    @action(detail=False, methods=['post'])
    def upload_avatar(self, request):
        """Загрузить аватар пользователя - возвращает оба формата для совместимости"""
        if 'avatar' not in request.FILES:
            return Response({'error': 'Файл не загружен'}, status=status.HTTP_400_BAD_REQUEST)
        
        request.user.avatar = request.FILES['avatar']
        request.user.save()
        
        # Возвращаем оба формата для совместимости
        return Response({
            'url': request.user.avatar.url,  # Старый формат (для обратной совместимости)
            'avatar': {  # Новый формат (для profile.js)
                'src': request.user.avatar.url,
                'alt': f'{request.user.first_name} {request.user.last_name}'.strip()
            }
        })


# Простые функции для альтернативных эндпоинтов (уровень модуля)
@api_view(['POST'])
@permission_classes([AllowAny])
def sign_in(request):
    """Альтернативный эндпойнт для входа"""
    import json
    from django.contrib.auth import login
    
    # Получаем данные из JSON тела запроса
    try:
        print(f"=== SIGN_IN DEBUG ===")
        print(f"Request method: {request.method}")
        print(f"Request data: {request.data}")
        print(f"Request content type: {request.content_type}")
        
        data = request.data
        print(f"Parsed data: {data}")
        print(f"Data type: {type(data)}")
    except Exception as e:
        print(f"Error parsing data: {e}")
        return Response({
            'data': None,
            'status': 'error',
            'error': 'Invalid JSON data'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    username = data.get('username')
    password = data.get('password')
    print(f"Extracted username: '{username}'")
    print(f"Extracted password: '{password}'")
    
    # Пробуем аутентификацию по username
    print(f"Attempting authenticate(username='{username}', password='{password}')")
    user = authenticate(username=username, password=password)
    print(f"Authenticate result: {user}")
    
    # Если не получилось, пробуем по email
    if not user:
        print(f"Trying email authentication...")
        user = authenticate(email=username, password=password)
        print(f"Email authenticate result: {user}")
    
    if user:
        print(f"Success! User: {user.username}")
        # Создаем сессию для пользователя
        print(f"Calling login(request, user)")
        login(request, user)
        print(f"Session created")
        
        return Response({
            'user': UserSerializer(user).data
        })
    
    print(f"Authentication failed - returning 401")
    return Response({
        'data': None,
        'status': 'error'
    }, status=status.HTTP_401_UNAUTHORIZED)

@api_view(['POST'])
@permission_classes([AllowAny])
def sign_up(request):
    """Альтернативный эндпойнт для регистрации"""
    import json
    import logging
    
    # Настройка логирования
    logging.basicConfig(level=logging.DEBUG)
    logger = logging.getLogger(__name__)
    
    # Получаем данные из JSON тела запроса
    try:
        raw_data = request.body.decode('utf-8')
        logger.debug(f"Raw request body: {raw_data}")
        data = json.loads(raw_data)
        logger.debug(f"Parsed JSON data: {data}")
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        logger.error(f"JSON parse error: {e}")
        return Response({
            'data': None,
            'status': 'error',
            'error': 'Invalid JSON data'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    name = data.get('name')
    username = data.get('username')
    email = data.get('email')
    phone = data.get('phone')
    password = data.get('password')
    
    # Логируем все полученные поля
    logger.debug(f"Extracted fields:")
    logger.debug(f"  name: '{name}' (type: {type(name)})")
    logger.debug(f"  username: '{username}' (type: {type(username)})")
    logger.debug(f"  email: '{email}' (type: {type(email)})")
    logger.debug(f"  phone: '{phone}' (type: {type(phone)})")
    logger.debug(f"  password: '{password}' (type: {type(password)})")
    
    # Проверяем обязательные поля для User модель
    logger.debug(f"REQUIRED_FIELDS: {User.REQUIRED_FIELDS}")
    logger.debug(f"USERNAME_FIELD: {User.USERNAME_FIELD}")
    
    # ВСЕ поля должны приходить из формы фронтенда - НЕ ГЕНЕРИРУЕМ НИЧЕГО!
    
    try:
        # Создаем пользователя с last_name как пустая строка, если name предоставлено
        last_name = ""  # Форма не отправляет last_name
        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=name,
            last_name=last_name,
            email=email,
            phone=phone
        )
        logger.debug(f"✅ User created successfully: {user.username}")
        return Response({
            'data': {
                'user': UserSerializer(user).data
            },
            'status': 'success'
        })
    except Exception as e:
        logger.error(f"❌ User creation error: {e}")
        return Response({
            'data': None,
            'status': 'error',
            'error': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)


def sign_out(request):
    """Альтернативный эндпойнт для выхода"""
    if request.user.is_authenticated:
        return JsonResponse({'success': True})
    return JsonResponse({'error': 'Пользователь не аутентифицирован'}, status=401)
