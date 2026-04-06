"""WhatsApp notification service using Twilio"""
from twilio.rest import Client
from typing import Optional
from app.core.config import settings


class WhatsAppService:
    """Service for sending WhatsApp notifications via Twilio"""
    
    def __init__(self):
        self.enabled = settings.twilio_enabled
        self.account_sid = settings.twilio_account_sid
        self.auth_token = settings.twilio_auth_token
        self.from_number = settings.twilio_whatsapp_from
        self.recipient_numbers = [
            settings.twilio_whatsapp_to_pragati,
            settings.twilio_whatsapp_to_shubham
        ]
        
        # Initialize Twilio client if enabled
        if self.enabled and self.account_sid and self.auth_token:
            try:
                self.client = Client(self.account_sid, self.auth_token)
                print("✓ Twilio WhatsApp client initialized")
            except Exception as e:
                print(f"✗ Failed to initialize Twilio client: {e}")
                self.enabled = False
                self.client = None
        else:
            self.client = None
            print("ℹ️  Twilio WhatsApp is disabled or not configured")
    
    def send_reminder_whatsapp(
        self,
        license_no: str,
        company_name: str,
        validity_date: str,
        days_until_expiry: int,
        reminder_type: str = "initial"
    ) -> bool:
        """
        Send license expiry reminder via WhatsApp
        
        Args:
            license_no: FSSAI License number
            company_name: Company name
            validity_date: Validity date
            days_until_expiry: Number of days until license expires
            reminder_type: Type of reminder (initial, final_10, final_5, final_1)
        
        Returns:
            bool: True if sent successfully, False otherwise
        """
        if not self.enabled or not self.client:
            print("ℹ️  WhatsApp notifications are disabled")
            return False
        
        try:
            # Create message content
            message_body = self._create_message_template(
                license_no=license_no,
                company_name=company_name,
                validity_date=validity_date,
                days_until_expiry=days_until_expiry,
                reminder_type=reminder_type
            )
            
            # Send to all recipients
            success_count = 0
            for to_number in self.recipient_numbers:
                if not to_number:
                    continue
                
                try:
                    message = self.client.messages.create(
                        from_=self.from_number,
                        body=message_body,
                        to=to_number
                    )
                    print(f"✓ WhatsApp sent to {to_number} (SID: {message.sid})")
                    success_count += 1
                except Exception as e:
                    print(f"✗ Failed to send WhatsApp to {to_number}: {e}")
            
            return success_count > 0
            
        except Exception as e:
            print(f"✗ WhatsApp send error: {e}")
            return False
    
    def _create_message_template(
        self,
        license_no: str,
        company_name: str,
        validity_date: str,
        days_until_expiry: int,
        reminder_type: str
    ) -> str:
        """Create WhatsApp message template"""
        
        # Determine urgency emoji and text
        if reminder_type == "final_1":
            urgency = "🚨 URGENT"
            message_prefix = "License expires *TOMORROW*!"
        elif reminder_type == "final_5":
            urgency = "⚠️ IMPORTANT"
            message_prefix = f"License expires in *{days_until_expiry} days*"
        elif reminder_type == "final_10":
            urgency = "⚠️ WARNING"
            message_prefix = f"License expires in *{days_until_expiry} days*"
        else:
            urgency = "🔔 REMINDER"
            message_prefix = f"License expires in *{days_until_expiry} days*"
        
        # Format message
        message = f"""
{urgency} - License Expiry Reminder

📄 *License No:* {license_no}
🏢 *Company:* {company_name}
📅 *Expiry Date:* {validity_date}
⏰ *Days Remaining:* {days_until_expiry}

{message_prefix}

Please take necessary action to renew this license before expiry.

_This is an automated reminder from License Tracker System_
        """.strip()
        
        return message
    
    def send_test_message(self, to_number: Optional[str] = None) -> bool:
        """Send a test WhatsApp message"""
        if not self.enabled or not self.client:
            print("✗ WhatsApp is not enabled")
            return False
        
        recipients = [to_number] if to_number else self.recipient_numbers
        
        test_message = """
🧪 *Test Message* - License Tracker System

This is a test message to verify WhatsApp integration is working.

✓ WhatsApp notifications are configured correctly!

_Sent from License Tracker System_
        """.strip()
        
        try:
            for recipient in recipients:
                if not recipient:
                    continue
                    
                message = self.client.messages.create(
                    from_=self.from_number,
                    body=test_message,
                    to=recipient
                )
                print(f"✓ Test WhatsApp sent to {recipient} (SID: {message.sid})")
            
            return True
        except Exception as e:
            print(f"✗ Test message failed: {e}")
            return False


# Singleton instance
whatsapp_service = WhatsAppService()
