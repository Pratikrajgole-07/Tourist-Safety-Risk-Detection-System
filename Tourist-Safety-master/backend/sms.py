
"""
Twilio SMS wrapper for Tourist Safety SOS.
"""

import os
from dotenv import load_dotenv

# Load environment variables from backend/.env
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

TWILIO_SID = os.getenv("TWILIO_SID")
TWILIO_TOKEN = os.getenv("TWILIO_TOKEN")
TWILIO_FROM = os.getenv("TWILIO_FROM")


def send_sms(to: str, body: str) -> str:
    if not all([TWILIO_SID, TWILIO_TOKEN, TWILIO_FROM, to]):
        return "not_configured"

    try:
        from twilio.rest import Client

        client = Client(TWILIO_SID, TWILIO_TOKEN)

        message = client.messages.create(
            body=body,
            from_=TWILIO_FROM,
            to=to
        )

        return "sent"

    except Exception as e:
        print(f"Twilio SMS error: {e}")
        return f"failed: {e}"
