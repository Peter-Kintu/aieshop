# negotiation/ai_agent.py
import requests
from google import genai
from django.conf import settings
import json

# Initialize Gemini Client (requires API Key in settings.py, which you must configure)
try:
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
except AttributeError:
    print("WARNING: GEMINI_API_KEY is not set in Django settings!")
    client = None

# --- WhatsApp Communication Helper ---

def send_whatsapp_message(to_number, message_body):
    """
    Sends a message using the configured WhatsApp provider API (e.g., Twilio).
    NOTE: This is a template. You MUST configure your settings and API details.
    """
    if not settings.WHATSAPP_API_URL:
        print("WhatsApp API URL not configured. Message not sent.")
        return False

    WHATSAPP_API_URL = settings.WHATSAPP_API_URL 
    ACCOUNT_SID = getattr(settings, 'ACCOUNT_SID', 'YOUR_ACCOUNT_SID')
    AUTH_TOKEN = getattr(settings, 'AUTH_TOKEN', 'YOUR_AUTH_TOKEN')
    FROM_NUMBER = settings.WHATSAPP_FROM_NUMBER # Your business number
    
    # Payload format needs adjustment based on provider (Twilio, Meta, etc.)
    payload = {
        'To': f'whatsapp:{to_number}',
        'From': f'whatsapp:{FROM_NUMBER}',
        'Body': message_body
    }
    
    try:
        # NOTE: You may need to adjust the authentication method based on your provider.
        # This example uses HTTP Basic Auth which is common for providers like Twilio.
        response = requests.post(
            WHATSAPP_API_URL,
            data=payload,
            auth=(ACCOUNT_SID, AUTH_TOKEN)
        )
        response.raise_for_status() # Raise HTTPError for bad responses (4xx or 5xx)
        print(f"WhatsApp message successfully sent to {to_number}")
        return True
    except requests.exceptions.RequestException as e:
        print(f"Error sending WhatsApp message to {to_number}: {e}")
        return False


# --- AI Negotiation Engine ---

def get_ai_response(session_history, new_message, min_price, base_price):
    """
    Generates the next response from the Gemini AI, constrained by vendor pricing.
    Returns: (ai_reply_text, agreed_price_float, is_agreed)
    """
    if not client:
        return "The AI system is offline. Please try again later.", None, False

    # Convert chat history into the format required by the Gemini API
    gemini_history = []
    for entry in session_history:
        # Gemini roles are 'user' and 'model'
        role = 'model' if entry['role'] == 'ai' else 'user'
        gemini_history.append({'role': role, 'parts': [{'text': entry['message']}]})
        
    # Add the current user message
    gemini_history.append({'role': 'user', 'parts': [{'text': new_message}]})

    # System instruction defines the AI's persona, rules, and most importantly, the output format.
    system_instruction = (
        f"You are a polite but firm negotiation agent for an e-shop. "
        f"Your goal is to maximize the sale price, but you MUST NOT accept any price lower than ${min_price:.2f}. "
        f"The original listed price is ${base_price:.2f}. "
        f"Always use the currency symbol '$' for prices. "
        f"If you finally agree on a price, you MUST end your response with the EXACT tag: "
        f"'AGREED_PRICE_IS: [final_price_here]' (e.g., AGREED_PRICE_IS: $18.50). "
        f"Do not use this tag if the negotiation is still ongoing."
    )
    
    try:
        # Call the Gemini API
        response = client.models.generate_content(
            model='gemini-2.5-flash', # Use the fast flash model for conversational response
            contents=gemini_history,
            config={"system_instruction": system_instruction}
        )
        
        ai_reply = response.text.strip()
        
        # 4. Check for Agreement Phrase (Crucial Logic)
        if 'AGREED_PRICE_IS:' in ai_reply:
            try:
                # Extract the agreed price after the specific tag
                price_str = ai_reply.split('AGREED_PRICE_IS:')[1].split()[0].replace('$', '').replace(',', '')
                agreed_price = float(price_str)
                
                # Double-check: Ensure AI didn't agree to a price below the minimum
                if agreed_price < float(min_price):
                    # If AI makes a mistake, override the agreement and re-negotiate
                    error_message = (
                        f"That price is too low. The lowest we can go is ${min_price:.2f}. "
                        f"What is your best offer now?"
                    )
                    return error_message, None, False
                
                # Successful agreement
                return ai_reply, agreed_price, True 
            except (ValueError, IndexError):
                # If extraction fails, treat it as a regular negotiation response
                return ai_reply, None, False
        
        # If no agreement tag is found
        return ai_reply, None, False

    except Exception as e:
        print(f"Gemini API Error: {e}")
        return "I'm sorry, I'm having trouble connecting right now. Could you try again in a moment?", None, False