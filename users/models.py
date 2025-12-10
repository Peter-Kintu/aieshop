# users/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    # Add a role field for clarity and permissions
    USER_ROLES = (
        ('BUYER', 'Buyer'),
        ('VENDOR', 'Vendor'),
        ('DELIVERY', 'Delivery Agent'),
        ('ADMIN', 'Administrator'),
    )
    role = models.CharField(max_length=10, choices=USER_ROLES, default='BUYER')
    phone_number = models.CharField(max_length=15, unique=True, null=True, blank=True)
    # Add any other fields specific to your users (e.g., vendor space rental status)

    def __str__(self):
        return self.username