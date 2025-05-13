from rest_framework import serializers
from .product_models import Product, CartItem, Payment

class ProductSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    stock_quantity = serializers.IntegerField(source='stock', required=False)
    
    class Meta:
        model = Product
        fields = [
            'id', 
            'name', 
            'description', 
            'price', 
            'stock',
            'stock_quantity',  # Alias for 'stock' to match form field name
            'category',
            'brand',
            'supplier',
            'warranty_period',
            'image', 
            'image_url',
            'created_at',
            'updated_at'
        ]
        extra_kwargs = {
            'stock': {'write_only': True},
            'created_at': {'read_only': True},
            'updated_at': {'read_only': True}
        }

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
        return None
    
    def validate(self, data):
        """
        Handle both 'stock' and 'stock_quantity' fields,
        prioritizing 'stock_quantity' if both are present
        """
        if 'stock_quantity' in self.initial_data and not 'stock' in data:
            try:
                data['stock'] = int(self.initial_data.get('stock_quantity'))
            except (ValueError, TypeError):
                raise serializers.ValidationError({"stock_quantity": "Must be a valid integer"})
        return data

class CartItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    product_id = serializers.IntegerField(write_only=True)
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = ['id', 'product', 'product_id', 'quantity', 'total_price', 'created_at', 'updated_at']

    def get_total_price(self, obj):
        return str(obj.quantity * obj.product.price)

class PaymentSerializer(serializers.ModelSerializer):
    avatar = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = Payment
        fields = [
            'id', 
            'name', 
            'email', 
            'address', 
            'avatar',
            'payment_method', 
            'total_amount', 
            'products',
            'created_at'
        ]