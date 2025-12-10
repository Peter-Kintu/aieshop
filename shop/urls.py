# shop/urls.py

from django.urls import path
from . import views

app_name = 'shop'

urlpatterns = [
    # Public facing views
    path('', views.product_list, name='product_list'),

    # 🤖 NEGOTIATION FLOW ENTRY POINT
    path('negotiate/<int:product_id>/start/', views.negotiation_start, name='negotiation_start'),

    # Vendor Management (Protected by @vendor_required)
    path('dashboard/', views.vendor_dashboard, name='vendor_dashboard'),
    path('products/new/', views.product_create, name='product_create'),
    path('products/<int:pk>/edit/', views.product_edit, name='product_edit'),
    path('products/<int:pk>/toggle/', views.product_toggle_availability, name='product_toggle_availability'),

    # 💳 Order/Checkout Flow (Protected by @login_required)
    path('checkout/<int:session_id>/pay/', views.checkout_and_pay, name='checkout_and_pay'),
    # SUCCESS PAGE ROUTE - Requires the Order ID
    path('payment/success/<int:order_id>/', views.payment_success, name='payment_success'),
]