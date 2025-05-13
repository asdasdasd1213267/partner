from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .product_views import ProductViewSet, CartItemViewSet, PaymentViewSet, GetCSRFTokenView

router = DefaultRouter()
router.register(r'products', ProductViewSet)
router.register(r'cart-items', CartItemViewSet)
router.register(r'payments', PaymentViewSet, basename='payment')

urlpatterns = [
    path('', include(router.urls)),
    path('payments/process/', PaymentViewSet.as_view({
        'post': 'process_payment'
    }), name='payment-process'),
    path('get-csrf-token/', GetCSRFTokenView.as_view(), name='get-csrf-token'),
]

