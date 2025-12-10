# negotiation/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # The public URL your WhatsApp provider must call
    path('whatsapp/webhook/', views.whatsapp_webhook, name='whatsapp_webhook'),
]