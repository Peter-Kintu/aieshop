# shop/tasks.py

from celery import shared_task
from negotiation.ai_agent import send_whatsapp_message
from shop.models import Order, Product
from users.models import CustomUser
from django.conf import settings
from django.urls import reverse
from .models import NegotiationSession
from decimal import Decimal
from django.db import transaction
from .notifications import notify_vendor_of_new_order, notify_delivery_agent  # ✅ Updated import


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
    1. Updates the session status and price.
    2. Creates the Order object (Status: PENDING_PAYMENT).
    3. Generates the secure payment link.
    4. Sends the payment link to the buyer via WhatsApp.
    """
    try:
        session = NegotiationSession.objects.select_related('buyer', 'product').get(id=session_id)
        agreed_price = Decimal(agreed_price_str)
        product = session.product
        buyer_phone_to_use = session.buyer.phone_number

        session.negotiated_price = agreed_price
        session.is_active = False

        order = Order.objects.create(
            buyer=session.buyer,
            total_paid=agreed_price,
            status='PENDING_PAYMENT',
        )
        order.products.add(product)
        order.save()

        session.order = order
        session.save()

        payment_url_path = reverse('shop:checkout_and_pay', kwargs={'session_id': session.id})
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
def handle_order_payment(order_id):  # ✅ Renamed to avoid conflict
    """
    This task is called after successful payment.
    It updates the order status to PAID and initiates fulfillment notifications.
    """
    try:
        order = Order.objects.select_related('buyer').prefetch_related('products').get(id=order_id)
        order.status = 'PAID'
        order.save()

        notify_vendor_of_new_order.delay(order.id)

        delivery_agent = get_delivery_agent()
        if delivery_agent:
            notify_delivery_agent.delay(order.id, delivery_agent.id)
        else:
            print(f"Warning: No delivery agent available to assign order {order_id}.")

        print(f"Order {order_id} payment confirmed. Vendor and Delivery notification tasks scheduled.")

    except Order.DoesNotExist:
        print(f"Order {order_id} not found during payment handling.")
    except Exception as e:
        print(f"Critical error in successful payment handler for order {order_id}: {e}")


@shared_task
def finalize_session_after_payment(session_id):  # ✅ Renamed to avoid conflict
    """
    Finalizes the negotiation session and creates a permanent Order record.
    This task is called asynchronously after a successful payment transaction.
    """
    try:
        with transaction.atomic():
            session = NegotiationSession.objects.select_for_update().get(id=session_id)

            if session.order:
                print(f"Order already exists for session {session_id}. Skipping creation.")
                return

            if not session.negotiated_price:
                raise ValueError(f"Session {session_id} has no negotiated price.")

            order = Order.objects.create(
                buyer=session.buyer,
                total_paid=session.negotiated_price,
                status='PAID'
            )
            order.products.add(session.product)
            order.save()

            session.order = order
            session.is_active = False
            session.save()

            notify_vendor_of_new_order.delay(order.id)
            print(f"SUCCESS: Order {order.id} created and session {session_id} closed.")

    except NegotiationSession.DoesNotExist:
        print(f"CRITICAL ERROR: NegotiationSession {session_id} not found.")
    except Exception as e:
        print(f"Error handling successful payment for session {session_id}: {e}")