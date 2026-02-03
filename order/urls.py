from django.urls import path
from . import views



urlpatterns = [
     path('new/', views.new_order, name="new_order"),
     path('allorders/', views.get_orders, name="get_orders"),
     path('allorders/<str:pk>/', views.get_order, name="get_order"),
     path('allorders/<str:pk>/update/', views.update_order_status, name="update_order_status"),
     path('allorders/<str:pk>/delete/', views.delete_order, name="delete_order"),
     path('create-checkout-session/', views.create_checkout_session, name="create_checkout_session"),
     path('allorders/webhook/', views.stripe_webhook, name="stripe_webhook"),

]
