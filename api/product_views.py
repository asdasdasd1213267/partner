from rest_framework import viewsets, status, views
from rest_framework.decorators import action, authentication_classes, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db import transaction
from django.middleware.csrf import get_token
from django.conf import settings
import logging

from .product_models import Product, CartItem, Payment
from .product_serializers import ProductSerializer, CartItemSerializer, PaymentSerializer

# Set up logger
logger = logging.getLogger(__name__)

class GetCSRFTokenView(views.APIView):
    """View to provide CSRF token for frontend forms"""
    permission_classes = [AllowAny]

    def get(self, request):
        token = get_token(request)
        return Response({'csrfToken': token})

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]  # Adjust based on your authentication needs

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        data = serializer.data
        logger.debug("Serialized product data: %s", data)
        return Response(data)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def create(self, request, *args, **kwargs):
        try:
            # Log request data for debugging
            logger.debug("Received product creation request: %s", request.data)
            
            # Handle stock_quantity to map to stock field
            if 'stock_quantity' in request.data and 'stock' not in request.data:
                request.data._mutable = True  # Make mutable if it's QueryDict
                request.data['stock'] = request.data['stock_quantity']
                
            serializer = self.get_serializer(data=request.data, context={'request': request})
            
            if not serializer.is_valid():
                logger.error("Validation errors: %s", serializer.errors)
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                
            self.perform_create(serializer)
            headers = self.get_success_headers(serializer.data)
            logger.info("Product created successfully: %s", serializer.data['name'])
            
            return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
        except Exception as e:
            logger.exception("Error creating product: %s", str(e))
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def update_stock(self, request, pk=None):
        try:
            product = self.get_object()
            new_stock = request.data.get('stock')
            if new_stock is not None:
                product.stock = int(new_stock)
                product.save()
                return Response({'status': 'stock updated', 'new_stock': product.stock})
            return Response({'error': 'stock value required'}, status=400)
        except Product.DoesNotExist:
            return Response({'error': 'product not found'}, status=404)
        except ValueError:
            return Response({'error': 'invalid stock value'}, status=400)

class CartItemViewSet(viewsets.ModelViewSet):
    queryset = CartItem.objects.all()
    serializer_class = CartItemSerializer
    permission_classes = [AllowAny]  # Adjust based on your authentication needs

    def create(self, request, *args, **kwargs):
        try:
            product_id = request.data.get('product_id')
            quantity = request.data.get('quantity', 1)
            
            # Validate product exists
            try:
                product = Product.objects.get(id=product_id)
            except Product.DoesNotExist:
                return Response(
                    {'detail': 'Product not found'},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Check stock availability
            if product.stock < quantity:
                return Response(
                    {'detail': 'Not enough stock available'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Create or update cart item
            cart_item, created = CartItem.objects.get_or_create(
                product=product,
                defaults={'quantity': quantity}
            )

            if not created:
                cart_item.quantity += quantity
                cart_item.save()

            # Update product stock
            product.stock -= quantity
            product.save()

            serializer = self.get_serializer(cart_item)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.exception("Error creating cart item: %s", str(e))
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def update(self, request, *args, **kwargs):
        try:
            cart_item = self.get_object()
            new_quantity = request.data.get('quantity')
            
            if new_quantity is None:
                return Response(
                    {'detail': 'Quantity is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Calculate quantity difference
            quantity_diff = new_quantity - cart_item.quantity
            
            # Check if enough stock is available
            if quantity_diff > 0 and cart_item.product.stock < quantity_diff:
                return Response(
                    {'detail': 'Not enough stock available'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Update product stock
            cart_item.product.stock -= quantity_diff
            cart_item.product.save()

            # Update cart item quantity
            cart_item.quantity = new_quantity
            cart_item.save()

            serializer = self.get_serializer(cart_item)
            return Response(serializer.data)

        except Exception as e:
            logger.exception("Error updating cart item: %s", str(e))
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def destroy(self, request, *args, **kwargs):
        try:
            cart_item = self.get_object()
            
            # Restore product stock
            cart_item.product.stock += cart_item.quantity
            cart_item.product.save()

            # Delete cart item
            cart_item.delete()

            return Response(status=status.HTTP_204_NO_CONTENT)

        except Exception as e:
            logger.exception("Error deleting cart item: %s", str(e))
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

class PaymentViewSet(viewsets.ModelViewSet):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [AllowAny]  # Adjust based on your authentication needs
    
    http_method_names = ['get', 'post', 'head']

    @action(detail=False, methods=['post'], url_path='process')
    def process_payment(self, request):
        try:
            with transaction.atomic():
                # Validate and process products data
                products_data = request.data.get('products', [])
                if not products_data:
                    return Response(
                        {'detail': 'No products selected for payment'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Handle multipart form data for file upload
                payment_data = {
                    'name': request.data.get('name'),
                    'email': request.data.get('email'),
                    'address': request.data.get('address'),
                    'payment_method': request.data.get('payment_method'),
                    'total_amount': request.data.get('total_amount'),
                    'products': products_data
                }

                # Handle avatar upload if present
                if 'avatar' in request.FILES:
                    payment_data['avatar'] = request.FILES['avatar']

                serializer = self.get_serializer(data=payment_data)
                serializer.is_valid(raise_exception=True)
                payment = serializer.save()

                # Process cart items and update stock
                cart_items = request.data.get('cart_items', [])
                if cart_items:
                    cart_items_queryset = CartItem.objects.filter(id__in=cart_items)
                    
                    # Update product stock
                    for cart_item in cart_items_queryset:
                        product = cart_item.product
                        if product.stock < cart_item.quantity:
                            raise ValueError(f"Not enough stock for {product.name}")
                        
                        product.stock -= cart_item.quantity
                        product.save()

                    # Clear cart items after successful stock update
                    cart_items_queryset.delete()

                return Response({
                    'order_id': payment.id,
                    'status': 'success',
                    'message': 'Payment processed successfully',
                    'data': {
                        'products': serializer.data.get('products', []),
                        'avatar': serializer.data.get('avatar'),
                        'name': serializer.data.get('name'),
                        'email': serializer.data.get('email'),
                        'address': serializer.data.get('address'),
                        'payment_method': serializer.data.get('payment_method'),
                        'total_amount': serializer.data.get('total_amount'),
                        'created_at': serializer.data.get('created_at')
                    }
                }, status=status.HTTP_201_CREATED)

        except ValueError as e:
            logger.exception("Value error processing payment: %s", str(e))
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            # Include more detailed error information
            logger.exception("Error processing payment: %s", str(e))
            error_detail = str(e)
            if hasattr(e, 'detail'):
                error_detail = e.detail
            return Response(
                {'detail': error_detail},
                status=status.HTTP_400_BAD_REQUEST
            )

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('latest') == 'true':
            return queryset.order_by('-created_at')[:1]
        return queryset.order_by('-created_at')