# negotiation/notifications.py

from celery import shared_task
from shop.models import Order
from users.models import CustomUser
from negotiation.ai_agent import send_whatsapp_message

@shared_task
def notify_vendor_of_new_order(order_id):
    try:
        order = Order.objects.select_related('buyer').prefetch_related('products').get(id=order_id)
        product = order.products.first()
        vendor = product.vendor  # Assuming Product has a vendor field

        message = (
            f"📦 New Order Received!\n\n"
            f"Order ID: {order.id}\n"
            f"Buyer: {order.buyer.full_name}\n"
            f"Total Paid: ${order.total_paid:.2f}"
        )
        send_whatsapp_message(vendor.phone_number, message)
    except Exception as e:
        print(f"Error notifying vendor for order {order_id}: {e}")

@shared_task
def notify_delivery_agent(order_id, agent_id):
    try:
        order = Order.objects.get(id=order_id)
        agent = CustomUser.objects.get(id=agent_id)

        message = (
            f"🚚 Delivery Assignment\n\n"
            f"Order ID: {order.id}\n"
            f"Buyer: {order.buyer.full_name}\n"
            f"Address: {order.buyer.address}"
        )
        send_whatsapp_message(agent.phone_number, message)
    except Exception as e:
        print(f"Error notifying delivery agent for order {order_id}: {e}")