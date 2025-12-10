from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.views import LoginView
from django.conf import settings
from .forms import VendorRegistrationForm, BuyerRegistrationForm

# --- VENDOR REGISTRATION ---
def vendor_register(request):
    """Handles the registration logic for users with the 'VENDOR' role."""
    if request.method == 'POST':
        form = VendorRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = 'VENDOR'  # ✅ Explicitly assign vendor role
            user.save()
            login(request, user)
            return redirect('shop:vendor_dashboard')
    else:
        form = VendorRegistrationForm()
    
    return render(request, 'users/vendor_register.html', {'form': form, 'role': 'Vendor'})

# --- BUYER REGISTRATION ---
def buyer_register(request):
    """Handles the registration logic for users with the 'BUYER' role."""
    if request.method == 'POST':
        form = BuyerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = 'BUYER'  # ✅ Explicitly assign buyer role
            user.save()
            login(request, user)
            return redirect('shop:product_list')
    else:
        form = BuyerRegistrationForm()
        
    return render(request, 'users/buyer_register.html', {'form': form, 'role': 'Buyer'})

# --- LOGIN VIEW ---
class CustomLoginView(LoginView):
    """Handles user login and redirects to 'next' if provided."""
    template_name = 'users/login.html'

    def get_success_url(self):
        """Redirect based on user role after login."""
        user = self.request.user
        if hasattr(user, 'role'):
            if user.role == 'VENDOR':
                return '/shop/dashboard/'
            elif user.role == 'BUYER':
                return '/shop/'
        return settings.LOGIN_REDIRECT_URL  # fallback

# --- LOGOUT VIEW ---
def custom_logout(request):
    """Logs out the user and redirects to login page."""
    logout(request)
    return redirect('users:login')