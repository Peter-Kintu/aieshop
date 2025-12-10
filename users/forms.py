from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import CustomUser

# --- Base Form for CustomUser ---
class CustomUserCreationForm(UserCreationForm):
    """
    A custom form for creating a new CustomUser.
    Used as a base for role-specific registration forms.
    """
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'role', 'phone_number')

# --- Registration Forms for Specific Roles ---

class VendorRegistrationForm(UserCreationForm):
    """
    Form specifically for Vendor registration.
    Role is hardcoded to 'VENDOR' and excluded from user input.
    """
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'phone_number')  # Exclude 'role'

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'VENDOR'
        if commit:
            user.save()
        return user

class BuyerRegistrationForm(UserCreationForm):
    """
    Form specifically for Buyer registration.
    Role is hardcoded to 'BUYER' and excluded from user input.
    """
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'phone_number')  # Exclude 'role'

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'BUYER'
        if commit:
            user.save()
        return user

# --- Optional: Admin/User Profile Update Form ---
class CustomUserChangeForm(UserChangeForm):
    """
    Form for updating user details, including role (admin use).
    """
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'role', 'phone_number')