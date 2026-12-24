import logging
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from app.utils import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

class TwilioService:
    def __init__(self):
        self.client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        self.whatsapp_number = settings.twilio_whatsapp_number

    def send_whatsapp_message(self, to_number: str, message: str) -> bool:
        """Send a WhatsApp message to the specified number."""
        try:
            message = self.client.messages.create(
                body=message,
                from_=f"whatsapp:{self.whatsapp_number}",
                to=f"whatsapp:{to_number}"
            )
            logger.info(f"WhatsApp message sent to {to_number}: SID {message.sid}")
            return True
        except TwilioRestException as e:
            logger.error(f"Failed to send WhatsApp message to {to_number}: {str(e)}")
            return False

# Singleton instance
twilio_service = TwilioService()