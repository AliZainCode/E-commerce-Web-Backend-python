from itertools import product
from django.shortcuts import get_object_or_404, render
import dotenv
import dotenv
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from product.models import Product
from .models import Order ,OrderItem
from order.serializers import OrderSerializer
import uuid
from rest_framework.pagination import PageNumberPagination
from order.filters import OrderFilter
import stripe
from utils.helpers import get_current_host
import os
from rest_framework import status
from django.contrib.auth.models import User

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_orders(request):
    #filter
    filterset = OrderFilter(request.GET, queryset=Order.objects.all())

    count = filterset.qs.count()
    #pagination
    resperpage = 1
    paginator = PageNumberPagination()
    paginator.page_size = resperpage

    queryset = paginator.paginate_queryset(filterset.qs, request)

    serializer = OrderSerializer(queryset, many=True)
    return Response({
       'count': count,
       'resperpage': resperpage,
       'orders': serializer.data
       })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_order(request, pk):
    order = Order.objects.get(id=pk)
    serializer = OrderSerializer(order, many=False)
    return Response({'order': serializer.data})


# Create your views here.
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def new_order(request):

    user = request.user
    data = request.data

    order_items = data['orderItems']

    if order_items and len (order_items) == 0 : 
        return Response ( { 'detail': 'No items in the order' }, status=400 )
    
    else:
        total_amount = sum(items['price'] * items['quantity'] for items in order_items)
        # Create order
        order = Order.objects.create( 
            # user = user,
            order_number=str(uuid.uuid4())[:10],
            street = data['street'],
            city = data['city'],
            state = data['state'],
            zip_code = data['zip_code'],
            phone_number = data['phone_number'],
            country = data['country'],
            total_amount = total_amount
        )

        for i in order_items:
           
           product = Product.objects.get( id = i['product'] )

           item = OrderItem.objects.create(
                product = product,
                order = order,
                name = product.name,
                quantity = i['quantity'],
                price = i['price'],
           )
           if product.stock < item.quantity:
            return Response({'detail': 'Not enough stock'}, status=400)
        product.stock -= item.quantity
        product.save()
           
        serializer = OrderSerializer(order, many = False)
        return Response(serializer.data)

@api_view(['PUT'])
@permission_classes([IsAuthenticated, IsAdminUser])
def update_order_status(request, pk):
    order = get_object_or_404(Order, id=pk)
    order.order_status = request.data['order_status']
    order.save()

    serializer = OrderSerializer(order, many=False)
    return Response({'message': 'Order was updated', 'order': serializer.data})

@api_view(['DELETE'])
@permission_classes([IsAuthenticated, IsAdminUser])
def delete_order(request, pk):
    order = get_object_or_404(Order, id=pk)
    order.delete()
    serializer = OrderSerializer(order, many=False)
    return Response({'message': 'Order was deleted'})

#Payment Gateway Integration with Stripe

stripe.api_key = os.environ.get('STRIPE_SECRET_KEY')

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_checkout_session(request):
    user = request.user
    data = request.data

    YOUR_DOMAIN = get_current_host(request)

    order_items = data['orderItems']

    shipping_details = {
        'street': data['street'],
        'city': data['city'],   
        'state': data['state'],
        'zip_code': data['zip_code'],
        'phone_number': data['phone_number'],
        'country': data['country'], 
        'user': user.id
    }

    checkout_order_items = []
    for item in order_items:
        checkout_order_items.append({
            'price_data': {
                'currency': 'usd',
                'product_data': {
                    'name': item['name'],
                    # 'images': [item['image']],
                    'metadata': {
                        'product_id': item['product']
                    }
                },
                'unit_amount': int(item['price'] * 100),  # amount in cents
            },
            'quantity': item['quantity'],
        })

    session = stripe.checkout.Session.create(
        payment_method_types=['card'],
        metadata = shipping_details,
        line_items = checkout_order_items,
        customer_email = user.email,
        mode = 'payment',
        # success_url = YOUR_DOMAIN,
        # cancel_url = YOUR_DOMAIN,
        
        success_url = f"{YOUR_DOMAIN}/payment/success/",
        cancel_url = f"{YOUR_DOMAIN}/payment/cancel/",

    )
    return Response({'session': session})

@api_view(['POST'])
def stripe_webhook(request):

    webhook_secret = os.environ.get('STRIPE_WEBHOOK_SECRET')
    payload = request.body
    sig_header = request.META['HTTP_STRIPE_SIGNATURE']
    # endpoint_secret = os.environ.get('STRIPE_WEBHOOK_SECRET')

    event = None

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, webhook_secret
        )
    except ValueError as e:
        # Invalid payload
        return Response ({'error': 'Invalid payload'}, status=status.HTTP_400_BAD_REQUEST )
    except stripe.error.SignatureVerificationError as e:
        # Invalid signature
        return Response({'error': 'Invalid signature'}, status=status.HTTP_400_BAD_REQUEST )

    # Handle the checkout.session.completed event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']

        print('session:', session)

        line_items = stripe.checkout.Session.list_line_items(session['id'])
        price = session['amount_total'] / 100  # Convert cents to dollars

        order = Order.objects.create(
            user = User(id = session.metadata.user),
            street=session.metadata.street,
            city=session.metadata.city,
            state=session.metadata.state,
            zip_code=session.metadata.zip_code,
            phone_number=session.metadata.phone_number,
            country=session.metadata.country,
            total_amount=price,
            payment_status="Paid",
            payment_mode="CARD"
        )
        for item in line_items['data']:
            line_product = stripe.Product.retrieve(item.price.product)
            product_id = line_product.metadata['product_id']
            product = Product.objects.get(id=product_id)

            order_item = OrderItem.objects.create(
                product=product,
                order=order,
                name=product.name,
                quantity=item.quantity,
                price=item.price.unit_amount / 100  # Convert cents to dollars
                # image=product.image[0]
            )
            product.stock -= order_item.quantity
            product.save()

    return Response(status=200)
