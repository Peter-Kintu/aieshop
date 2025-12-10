from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from django.views.generic.base import RedirectView

# --- FIX: Define the app_name namespace ---
app_name = 'users'

urlpatterns = [
    # Redirect /users/ to /users/login/
    path('', RedirectView.as_view(url='login/', permanent=False), name='user_index'),

    # User Registration
    path('register/vendor/', views.vendor_register, name='vendor_register'),
    path('register/buyer/', views.buyer_register, name='buyer_register'),

    # Authentication
    path('login/', auth_views.LoginView.as_view(template_name='users/login.html'), name='login'),
    path('logout/', views.custom_logout, name='logout'),
]