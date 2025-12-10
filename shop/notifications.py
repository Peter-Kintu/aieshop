# shop/notifications.py
from celery import shared_task
# Assuming negotiation.ai_agent is for a real WhatsApp API integration
# from negotiation.ai_agent import send_whatsapp_message 
from shop.models import Order
from users.models import CustomUser


@shared_task
def notify_vendor_of_new_order(order_id):
    """
    Simulates sending a notification to the vendor that their product has been paid for.
    """
    try:
        order = Order.objects.select_related('buyer').prefetch_related('products').get(id=order_id)
        # Assumes Order.products is a ManyToManyField, grab the first product's vendor
        product = order.products.first() 
        vendor = product.vendor
        
        # --- Notification Logic Simulation ---
        message = (
            f"💰 NEW ORDER PAID! Order ID: {order.id}. "
            f"Product: {product.name}. "
            f"Total Paid: ${order.total_paid:.2f}. "
            f"Please prepare the item for pickup."
        )
        
        # In a real app, send the actual message:
        # send_whatsapp_message(vendor.phone_number, message)
        
        print(f"SUCCESS: Vendor ({vendor.username}) notified of new paid Order: {order.id}")
        
    except Order.DoesNotExist:
        print(f"Notification error: Order {order_id} not found.")
    except Exception as e:
        print(f"Error notifying vendor for order {order_id}: {e}")


@shared_task
def notify_delivery_agent(order_id, delivery_agent_id):
    """
    Simulates sending a notification to the delivery agent with the order details.
    """
    try:
        order = Order.objects.select_related('delivery_agent').prefetch_related('products').get(id=order_id)
        agent = CustomUser.objects.get(id=delivery_agent_id)
        
        # Assumes Order.products is M2M, grab the first product for context
        product = order.products.first()
        
        # --- Notification Logic Simulation ---
        message = (
            f"📦 NEW DELIVERY JOB! Order ID: {order.id}. "
            f"Item: {product.name}. "
            f"Pickup from Vendor: {product.vendor.username}. "
            f"Delivery Address: {order.shipping_address or '[Address Missing/Placeholder]'}. "
            f"Current Status: {order.get_status_display()}"
        )
        
        # In a real app, send the actual message:
        # send_whatsapp_message(agent.phone_number, message)
        
        print(f"SUCCESS: Delivery Agent ({agent.username}) notified for Order: {order.id}")
        
    except Order.DoesNotExist:
        print(f"Notification error: Order {order_id} not found.")
    except CustomUser.DoesNotExist:
        print(f"Notification error: Delivery Agent {delivery_agent_id} not found.")
    except Exception as e:
        print(f"Error notifying delivery agent for order {order_id}: {e}")