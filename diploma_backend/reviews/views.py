from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from products.models import Product
from .models import Review
from .serializers import ReviewSerializer

class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        return queryset

    def create(self, request, *args, **kwargs):
        product_id = request.data.get('product')
        rate = request.data.get('rate')
        text = request.data.get('text')

        if not all([product_id, rate, text]):
            return Response({
                'error': 'product, rate и text обязательны'
            }, status=status.HTTP_400_BAD_REQUEST)

        product = get_object_or_404(Product, id=product_id)

        # Проверяем, что пользователь не оставлял отзыв на этот товар
        if Review.objects.filter(user=request.user, product=product).exists():
            return Response({
                'error': 'Вы уже оставили отзыв на этот товар'
            }, status=status.HTTP_400_BAD_REQUEST)

        review = Review.objects.create(
            user=request.user,
            product=product,
            rate=rate,
            text=text
        )

        serializer = ReviewSerializer(review)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'])
    def create_review(self, request):
        product_id = request.data.get('product_id')
        rate = request.data.get('rate')
        text = request.data.get('text')

        if not all([product_id, rate, text]):
            return Response({
                'error': 'product_id, rate и text обязательны'
            }, status=status.HTTP_400_BAD_REQUEST)

        product = get_object_or_404(Product, id=product_id)

        # Проверяем, что пользователь не оставлял отзыв на этот товар
        if Review.objects.filter(user=request.user, product=product).exists():
            return Response({
                'error': 'Вы уже оставили отзыв на этот товар'
            }, status=status.HTTP_400_BAD_REQUEST)

        review = Review.objects.create(
            user=request.user,
            product=product,
            rate=rate,
            text=text
        )

        serializer = ReviewSerializer(review)

        return Response(serializer.data, status=status.HTTP_201_CREATED)
