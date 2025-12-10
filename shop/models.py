# shop/models.py
from django.db import models
from users.models import CustomUser

class Product(models.Model):
    vendor = models.ForeignKey(
        CustomUser, 
        on_delete=models.CASCADE, 
        limit_choices_to={'role': 'VENDOR'}
    )
    name = models.CharField(max_length=200)
    description = models.TextField()
    
    # ✅ NEW FIELD: Product Image URL
    image_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        help_text="Direct link to the product image (e.g., from an image host)."
    )
    
    base_price = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Crucial field for the AI negotiation logic
    minimum_acceptable_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        help_text="The lowest price the vendor will accept (hidden from buyer)."
    )
    is_available = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} by {self.vendor.username}"

class Order(models.Model):
    buyer = models.ForeignKey(
        CustomUser, 
        on_delete=models.SET_NULL, 
        null=True, 
        limit_choices_to={'role': 'BUYER'}
    )
    products = models.ManyToManyField(Product)
    total_paid = models.DecimalField(max_digits=10, decimal_places=2)
    order_date = models.DateTimeField(auto_now_add=True)

    # 🚚 NEW FIELDS REQUIRED FOR DELIVERY 🚚
    delivery_agent = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deliveries',
        limit_choices_to={'role': 'DELIVERY'},
        help_text="The agent assigned to this delivery."
    )
    shipping_address = models.CharField(max_length=255, null=True, blank=True)
    city = models.CharField(max_length=100, null=True, blank=True)
    
    # Status tracks the order lifecycle
    STATUS_CHOICES = (
        ('PENDING_PAYMENT', 'Pending Payment'),
        ('PAID', 'Paid, Awaiting Dispatch'), # Item is paid, waiting to be handed over to delivery
        ('IN_TRANSIT', 'In Transit'), 		# Item is with the delivery agent
        ('DELIVERED', 'Delivered'),
        ('CANCELED', 'Canceled'),
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING_PAYMENT')

    def __str__(self):
        return f"Order #{self.id} - {self.status}"