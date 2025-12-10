# shop/task.py

from celery import shared_task
# Assuming negotiation.ai_agent is for a real WhatsApp API integration
from negotiation.ai_agent import send_whatsapp_message 
from shop.models import Order, Product
from users.models import CustomUser
from django.conf import settings
from django.urls import reverse
# 🎯 FIX: Correctly import NegotiationSession from the negotiation app
from negotiation.models import NegotiationSession
from decimal import Decimal
from django.db import transaction
# ✅ FIX: This import is now satisfied by the new shop/notifications.py file
from .notifications import notify_vendor_of_new_order, notify_delivery_agent 


def get_delivery_agent():
    """
    Finds an available delivery agent. 
    Returns a CustomUser object with role='DELIVERY' or None.
    """
    try:
        # Placeholder: In a real system, use geo-location/load balancing
        return CustomUser.objects.filter(role='DELIVERY').first()
    except Exception as e:
        print(f"Error fetching delivery agent: {e}")
        return None


@shared_task
def finalize_negotiation_and_send_payment_link(session_id, agreed_price_str, buyer_phone):
    """
    Called after the AI successfully reaches an agreement.
    1. Creates/updates the Order object (Status: PENDING_PAYMENT).
    2. Generates the secure payment link.
    3. Sends the payment link to the buyer via WhatsApp.
    """
    try:
        session = NegotiationSession.objects.select_related('buyer', 'product').get(id=session_id)
        agreed_price = Decimal(agreed_price_str)
        product = session.product
        buyer_phone_to_use = buyer_phone or session.buyer.phone_number

        session.negotiated_price = agreed_price
        session.is_active = False # Deactivate the session after agreement

        # Create or update Order (If Order creation is tied to the negotiation agreement)
        if session.order:
            order = session.order
            order.total_paid = agreed_price
            order.status = 'PENDING_PAYMENT'
            order.save()
        else:
            order = Order.objects.create(
                buyer=session.buyer,
                total_paid=agreed_price,
                status='PENDING_PAYMENT',
            )
            order.products.add(product)
            order.save()
            session.order = order
            session.save()

        # Generate the link for the user to visit to complete payment
        payment_url_path = reverse('shop:checkout_and_pay', kwargs={'session_id': session.id})
        # NOTE: You must set settings.BASE_URL in your Django settings for this to work
        payment_link = f"{settings.BASE_URL}{payment_url_path}" 

        message = (
            f"🎉 Congratulations! We agreed on a final price of ${agreed_price:.2f} for the {product.name}."
            f"\n\nTo complete your purchase, please click the secure payment link below:\n{payment_link}"
            f"\n\n(This negotiation session is now closed.)"
        )

        send_whatsapp_message(buyer_phone_to_use, message)
        print(f"Payment link sent for session {session_id} to {buyer_phone_to_use} at price {agreed_price}")

    except NegotiationSession.DoesNotExist:
        print(f"Error: Negotiation session {session_id} not found.")
    except Exception as e:
        print(f"Critical error in finalizing negotiation for session {session_id}: {e}")


@shared_task
def process_successful_order_payment(order_id):  
    """
    This task runs after successful payment (triggered from checkout_and_pay view).
    It updates the order status, notifies the vendor, assigns a delivery agent, and notifies the agent.
    """
    try:
        with transaction.atomic():
            # Lock the order to prevent race conditions during status update
            order = Order.objects.select_for_update().select_related('buyer').prefetch_related('products').get(id=order_id)
            
            # 1. Update Order Status
            order.status = 'PAID'
            order.save()

            # 2. Notify Vendor
            notify_vendor_of_new_order.delay(order.id)
            print(f"Vendor notification task scheduled for Order {order_id}.")

            # 3. Assign and Notify Delivery Agent 
            delivery_agent = get_delivery_agent()
            if delivery_agent:
                order.delivery_agent = delivery_agent
                order.status = 'IN_TRANSIT' # Update status to reflect dispatch
                order.save()

                # Send the notification to the delivery agent
                notify_delivery_agent.delay(order.id, delivery_agent.id) 
                print(f"Delivery agent {delivery_agent.username} assigned and notification scheduled for Order {order_id}.")
            else:
                print(f"Warning: No delivery agent available. Order {order_id} remains PAID/AWAITING DISPATCH.")

        print(f"Order {order_id} payment confirmed and fulfillment process started.")

    except Order.DoesNotExist:
        print(f"Order {order_id} not found during payment handling.")
    except Exception as e:
        print(f"Critical error in successful payment handler for order {order_id}: {e}")


@shared_task
def finalize_session_after_payment(session_id): 
    """Wrapper task that calls the definitive order payment processor (used for backward compatibility)."""
    try:
        session = NegotiationSession.objects.get(id=session_id)
        if session.order:
            # Call the main, robust task
            process_successful_order_payment.delay(session.order.id)
            session.is_active = False
            session.save()
        else:
            print(f"CRITICAL ERROR: NegotiationSession {session_id} has no associated Order.")
            
    except NegotiationSession.DoesNotExist:
        print(f"CRITICAL ERROR: NegotiationSession {session_id} not found.")
    except Exception as e:
        print(f"Error finalizing session {session_id}: {e}")