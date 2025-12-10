from django import forms
from .models import Product

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        # 'vendor' is excluded; it's set automatically in the view
        # ✅ 'image_url' has been added to the fields list.
        fields = ['name', 'description', 'base_price', 'minimum_acceptable_price', 'image_url', 'is_available']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border rounded-lg',
                'placeholder': 'Enter product name'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-3 py-2 border rounded-lg',
                'rows': 4,
                'placeholder': 'Describe your product'
            }),
            'base_price': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border rounded-lg',
                'placeholder': 'e.g. 49.99'
            }),
            'minimum_acceptable_price': forms.NumberInput(attrs={
                'class': 'w-full px-3 py-2 border rounded-lg',
                'placeholder': 'Lowest price you’ll accept'
            }),
            # ✅ NEW WIDGET FOR IMAGE URL
            'image_url': forms.URLInput(attrs={
                'class': 'w-full px-3 py-2 border rounded-lg',
                'placeholder': 'Paste image URL here (e.g., https://i.imgur.com/example.jpg)'
            }),
            'is_available': forms.CheckboxInput(attrs={
                'class': 'mr-2 leading-tight'
            }),
        }