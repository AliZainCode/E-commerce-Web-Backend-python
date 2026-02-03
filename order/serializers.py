from rest_framework import serializers
from .models import Order, OrderItem

class OrderItemSerialier(serializers.ModelSerializer):

    class Meta:
        model = OrderItem
        fields = '__all__'
        # The Meta inner class tells DRF: Which model it’s connected to (OrderItem) Which fields to include ('__all__' = all model fields)

class OrderSerializer(serializers.ModelSerializer):

    orderitem = serializers.SerializerMethodField(method_name='get_order_items', read_only=True)

    class Meta:
        model = Order
        fields = '__all__'

    def get_order_items(self, obj):

        order_items = obj.orderitems.all()
        serializer = OrderItemSerialier(order_items, many=True)
        return serializer.data