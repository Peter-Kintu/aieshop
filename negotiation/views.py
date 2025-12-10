# negotiation/views.py
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse
from django.conf import settings 
import json
from .models import NegotiationSession
from users.models import CustomUser
from shop.models import Product
from .ai_agent import get_ai_response, send_whatsapp_message
from .tasks import finalize_negotiation_and_send_payment_link # NEW IMPORT

# IMPORTANT: Webhooks typically require CSRF exemption
@csrf_exempt
def whatsapp_webhook(request):
    """
    Handles incoming POST messages from the WhatsApp API provider.
    """
    if request.method == 'POST':
        # 1. Parse the Incoming Message (Adjust based on your provider: Twilio, Meta, etc.)
        try:
            # Example parsing for a generic JSON webhook payload
            # NOTE: You will need to customize this heavily for your specific provider.
            data = json.loads(request.body)
            buyer_phone = data.get('From') # The buyer's number (e.g., +1234567890)
            buyer_message = data.get('Body') # The text message
            
            # Simple check for required fields
            if not buyer_phone or not buyer_message:
                return HttpResponse('Missing required data', status=400)
            
            # Sanitize phone number to remove whatsapp: prefix if present
            buyer_phone = buyer_phone.replace('whatsapp:', '').strip()
            
            # 2. Identify the Buyer and Session
            try:
                # Find the buyer in your database based on phone number
                # NOTE: You MUST ensure users register with their WhatsApp number.
                buyer = CustomUser.objects.get(phone_number=buyer_phone, role='BUYER')
            except CustomUser.DoesNotExist:
                # Handle unknown users (e.g., send a "Please register" message)
                send_whatsapp_message(buyer_phone, "Welcome! It looks like you're new. Please visit our website to register as a Buyer and start a negotiation.")
                return HttpResponse('User not found, initial response sent', status=200)

            # 3. Find/Create Session
            try:
                # Try to find an active session for this buyer
                session = NegotiationSession.objects.filter(buyer=buyer, is_active=True).latest('created_at')
                product = session.product
                
            except NegotiationSession.DoesNotExist:
                # No active session: This must be the START of a negotiation.
                # The first message *must* contain a product ID (e.g., "Negotiate for Product ID 123").
                
                # Simple Product ID extraction logic
                import re
                match = re.search(r'ID\s*(\d+)', buyer_message, re.IGNORECASE)
                if not match:
                    send_whatsapp_message(buyer_phone, "Welcome! Please start a negotiation by including 'Product ID [Number]' in your message. Find the ID on our website.")
                    return HttpResponse('New session needs ID', status=200)

                product_id = match.group(1)
                try:
                    product = Product.objects.get(id=product_id, is_available=True)
                    # Create the new session
                    session = NegotiationSession.objects.create(buyer=buyer, product=product)
                    
                    # Initial AI Greeting (before the AI processes the first negotiation message)
                    initial_reply = (
                        f"Hello, I'm the AI Negotiator. I see you're interested in the {product.name}. "
                        f"The price is ${product.base_price:.2f}. "
                        f"What is the best offer you're willing to make?"
                    )
                    send_whatsapp_message(buyer_phone, initial_reply)
                    session.history.append({'role': 'ai', 'message': initial_reply})
                    session.save()
                    
                    return HttpResponse('New session created and initiated', status=200)
                    
                except Product.DoesNotExist:
                    send_whatsapp_message(buyer_phone, f"I couldn't find a product with ID {product_id}. Please check the ID on our website.")
                    return HttpResponse('Invalid Product ID', status=200)
            
            # --- Active Session Processing ---
            
            # 4. Call the AI Engine
            ai_reply, agreed_price, is_agreed = get_ai_response(
                session_history=session.history,
                new_message=buyer_message,
                min_price=product.minimum_acceptable_price,
                base_price=product.base_price
            )
            
            # 5. Update Session History
            session.history.append({'role': 'user', 'message': buyer_message})
            session.history.append({'role': 'ai', 'message': ai_reply})
            session.save() # Save the history immediately
            
            # 6. Check for Agreement and Trigger Fulfillment (CRITICAL STEP)
            if is_agreed and agreed_price is not None:
                # Asynchronously finalize the order and send the payment link
                finalize_negotiation_and_send_payment_link.delay(
                    session_id=session.id, 
                    agreed_price_str=str(agreed_price), # Pass as string to avoid Decimal serialization issues
                    buyer_phone=buyer_phone
                )
                # The AI's final reply (containing the AGREED_PRICE_IS: tag) will be sent by the Celery task, 
                # but we can send a brief confirmation immediately.
                # NOTE: The Celery task will send the *final* message with the payment link.
                return HttpResponse('Negotiation complete, payment link is being processed.', status=200)
            
            # 7. Send Regular Response
            # If no agreement, send the AI's regular negotiation response
            send_whatsapp_message(buyer_phone, ai_reply)
            
            return HttpResponse('Message processed and reply sent', status=200)
            
        except Exception as e:
            # Log the error for debugging
            print(f"Webhook error: {e}")
            return HttpResponse('Error processing request', status=500)

    return HttpResponse('Method not allowed', status=405)