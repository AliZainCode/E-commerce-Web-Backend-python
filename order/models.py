from django.db import models
from django.contrib.auth.models import User
from product.models import Product

# Create your models here.
class PaymentStatus(models.TextChoices):
    paid = 'PAID', 'Paid'
    unpaid = 'UNPAID', 'Unpaid'

class OrderStatus(models.TextChoices):
    pending = 'PENDING', 'Pending'
    shipped = 'SHIPPED', 'Shipped'
    delivered = 'DELIVERED', 'Delivered'
    cancelled = 'CANCELLED', 'Cancelled'

class PaymentMode(models.TextChoices):
    COD = 'COD', 'Cash on Delivery'
    CARD = 'CARD', 'Card Payment'


class Order(models.Model):

    order_number = models.CharField(max_length = 20, unique=True)
    street = models.CharField(max_length = 100, default = "", blank = True)
    city = models.CharField(max_length = 50, default = "", blank = True)
    state = models.CharField(max_length = 50, default = "", blank = True)
    zip_code = models.CharField(max_length = 20, default = "", blank = True)
    phone_number = models.CharField(max_length = 20, default = "", blank = True)
    country = models.CharField(max_length = 50, default = "", blank = True)
    total_amount = models.DecimalField(max_digits = 10, decimal_places = 2, default = 0)
    payment_status = models.CharField(
        max_length = 20, 
        choices = PaymentStatus.choices, 
        default = PaymentStatus.unpaid
          )
    order_status = models.CharField( 
        max_length = 20,
        choices = OrderStatus.choices,
        default = OrderStatus.pending
        )
    payment_mode = models.CharField(
        max_length = 20,
        choices = PaymentMode.choices,
        default = PaymentMode.COD
        )
    user = models.ForeignKey(User, on_delete = models.SET_NULL, null = True)
    created_at = models.DateTimeField(auto_now_add = True)

    def __str__(self):
        return str(self.id)
    # str(self.id) Converts the object’s numeric ID to a string it is used in admin panel


class OrderItem(models.Model):
    product = models.ForeignKey(Product, on_delete = models.SET_NULL, null = True)
    order = models.ForeignKey(Order, on_delete = models.CASCADE, related_name = 'orderitems')
    name = models.CharField(max_length = 100, default = "", blank = True)
    quantity = models.IntegerField(default = 1)
    price = models.DecimalField(max_digits = 10, decimal_places = 2, blank = False)
    # image = models.CharField(max_length = 200, default = "", blank = True)

    def __str__ (self):
        return str(self.name)




