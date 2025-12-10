from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, Http404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from decimal import Decimal

from .models import Product, Order
from negotiation.models import NegotiationSession # Correct import
from .task import finalize_negotiation_and_send_payment_link, process_successful_order_payment
from .forms import ProductForm

# --- Helper functions for role checks ---
def is_vendor(user):
    """Checks if the user has the 'VENDOR' role."""
    return user.is_authenticated and hasattr(user, 'role') and user.role == 'VENDOR'

def vendor_required(view_func):
    """Custom decorator that preserves 'next' parameter for vendor-only views."""
    def _wrapped_view(request, *args, **kwargs):
        if not is_vendor(request.user):
            return redirect_to_login(request.get_full_path(), login_url='/users/login/')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

# =========================================================
# PUBLIC FACING VIEWS
# =========================================================

def product_list(request):
    """Displays a list of all products for sale."""
    products = Product.objects.filter(is_available=True)
    context = {
        'products': products,
        'message': "Welcome to the AI E-Shop! Click a product to start negotiating via WhatsApp!",
        'page_title': "All Products"
    }
    return render(request, 'shop/product_list.html', context)


@login_required
def negotiation_start(request, product_id):
    """
    Entry point to start a negotiation.
    1. Finds an existing active session or creates a new one.
    2. Simulates AI agreement at the product's minimum price.
    3. Triggers Celery task to send the payment link.
    """
    product = get_object_or_404(Product, id=product_id, is_available=True)

    # 1. Find or create session using try/except
    try:
        # 1a. Attempt to find an existing ACTIVE session for this user and product
        session = NegotiationSession.objects.get(
            buyer=request.user,
            product=product,
            is_active=True # Only query for an actively negotiating session
        )
    
    except NegotiationSession.DoesNotExist:
        # 1b. If no active session exists, create a new one
        session = NegotiationSession.objects.create(
            buyer=request.user,
            product=product,
            is_active=True,
            status='STARTED' # Now valid after model update
        )
    
    # 2. Simulate AI Negotiation Complete (Agreement reached at minimum acceptable price)
    agreed_price = product.minimum_acceptable_price
    
    # 3. Trigger the Celery task to finalize the negotiation and send the payment link
    buyer_phone = request.user.phone_number if hasattr(request.user, 'phone_number') else '123456789'
    
    # This task updates the session, sets is_active=False, creates the PENDING_PAYMENT order, and sends a WhatsApp link
    finalize_negotiation_and_send_payment_link.delay(
        session.id, 
        str(agreed_price), 
        buyer_phone
    )
    
    # 4. Redirect user immediately to the checkout page using the session ID
    return redirect('shop:checkout_and_pay', session_id=session.id)


# =========================================================
# VENDOR MANAGEMENT VIEWS
# =========================================================

@login_required
@vendor_required
def vendor_dashboard(request):
    """Vendor dashboard displaying their products, orders, and sales stats."""
    products = Product.objects.filter(vendor=request.user).order_by('-id')
    # Filter orders relevant to the vendor's products
    pending_orders = Order.objects.filter(products__vendor=request.user, status='PAID').distinct().count()
    context = {
        'vendor_name': request.user.username,
        'products': products,
        'stats': {
            'total_products': products.count(),
            'pending_orders': pending_orders
        },
        'page_title': "Vendor Dashboard"
    }
    return render(request, 'shop/vendor_dashboard.html', context)

@login_required
@vendor_required
def product_create(request):
    """Allows a vendor to create a new product listing."""
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save(commit=False)
            product.vendor = request.user
            product.save()
            return redirect('shop:vendor_dashboard')
    else:
        form = ProductForm()
    context = {
        'form': form,
        'page_title': 'Create New Product'
    }
    return render(request, 'shop/product_form.html', context)


@login_required
@vendor_required
def product_edit(request, pk):
    """Allows a vendor to edit an existing product."""
    product = get_object_or_404(Product, pk=pk, vendor=request.user)
    form = ProductForm(request.POST or None, instance=product)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('shop:vendor_dashboard') 
    return render(request, 'shop/product_edit.html', {
        'form': form,
        'product': product,
        'page_title': f"Edit {product.name}"
    })


@login_required
@vendor_required
def product_toggle_availability(request, pk):
    """Toggles the availability status of a product."""
    product = get_object_or_404(Product, pk=pk, vendor=request.user)
    if request.method == 'POST':
        product.is_available = not product.is_available
        product.save()
    return redirect('shop:vendor_dashboard')


# =========================================================
# CHECKOUT/ORDER VIEWS
# =========================================================

@login_required
def checkout_and_pay(request, session_id):
    """Handles the final payment step after negotiation."""
    session = get_object_or_404(NegotiationSession, id=session_id, buyer=request.user)
    order = session.order

    # Check order status before allowing payment
    if not order or order.status not in ['PENDING_PAYMENT', 'PAID']:
        return HttpResponse("<h1>Error: Order not ready for payment or negotiation incomplete.</h1>", status=400)
    
    # If already paid, skip to success view
    if order.status == 'PAID':
        return redirect('shop:payment_success', order_id=order.id)

    if request.method == 'POST':
        # 1. Simulate successful payment processing
        
        # 2. Trigger the Celery task to finalize order, notify vendor, and dispatch delivery.
        # This task will change order.status from PENDING_PAYMENT to PAID/IN_TRANSIT
        process_successful_order_payment.delay(order.id) 
        
        # 3. Immediately redirect the user to the success page with the Order ID
        return redirect('shop:payment_success', order_id=order.id)

    context = {
        'session': session,
        'order': order,
        'product': session.product,
        'final_price': session.negotiated_price or order.total_paid,
        'page_title': 'Complete Your Purchase'
    }
    return render(request, 'shop/checkout_and_pay.html', context)


def payment_success(request, order_id):
    """
    New view to confirm payment and inform about the asynchronous delivery process.
    """
    order = get_object_or_404(Order, id=order_id)
    
    context = {
        'order': order,
        'page_title': 'Payment Confirmed'
    }
    return render(request, 'shop/payment_success.html', context)