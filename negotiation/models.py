# negotiation/models.py
from django.db import models
from users.models import CustomUser
# ❌ REMOVED: from shop.models import Product 
# We use string references below to prevent a circular import.

class NegotiationSession(models.Model):
    # ✅ FIX: Use a string reference 'app_label.ModelName' to break the import cycle
    product = models.ForeignKey(
        'shop.Product', 
        on_delete=models.CASCADE
    ) 
    
    buyer = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    
    # Stores the raw JSON/text history of the back-and-forth chat with the buyer
    history = models.JSONField(
        default=list, 
        help_text="Stores the list of {'role': 'user/ai', 'message': '...'}"
    )
    
    # The price the AI finally secured
    negotiated_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Link to the order once payment is confirmed (Already a string reference, which is good practice)
    order = models.OneToOneField(
        'shop.Order', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        # NOTE: Using a try/except block here is good for robustness in admin/shell contexts
        try:
            return f"Session {self.id} for {self.product.name}"
        except Exception:
            return f"Session {self.id} (Product not yet loaded)"