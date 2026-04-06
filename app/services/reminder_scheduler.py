from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Dict
import json

from app.core.database import get_db
from app.services.email_service import email_service
from app.services.whatsapp_service import whatsapp_service


class LicenseReminderScheduler:
    """Scheduler for checking and sending license expiry reminders"""
    
    def __init__(self):
        self.reminder_email = "pragati.vishe@candorfoods.in"
    
    def parse_date(self, date_str: str) -> datetime:
        """Parse DD/MM/YYYY date string to datetime"""
        try:
            return datetime.strptime(date_str, "%d/%m/%Y")
        except ValueError:
            # Try DD-MM-YYYY format as fallback
            return datetime.strptime(date_str, "%d-%m-%Y")
    
    def parse_remind_me_in(self, remind_me_in: str) -> int:
        """Convert 'remind_me_in' string to days"""
        if not remind_me_in:
            return 30  # Default to 30 days
        
        remind_me_in = remind_me_in.lower()
        if "days" in remind_me_in:
            return int(remind_me_in.split()[0])
        elif "months" in remind_me_in or "month" in remind_me_in:
            months = int(remind_me_in.split()[0])
            return months * 30  # Approximate
        return 30
    
    def get_licenses_needing_reminder(self, db: Session) -> List[Dict]:
        """
        Get licenses that need reminder emails
        
        Logic:
        1. Check initial reminder based on "remind_me_in" setting
        2. Check final reminders at 10, 5, and 1 days before expiry
        3. Skip if reminder_ignored = True
        4. Skip if already sent recently (same day)
        """
        query = text("""
            SELECT 
                id,
                company_name,
                license_no,
                validity,
                remind_me_in,
                last_reminder_sent,
                reminder_ignored,
                reminders_sent_count,
                final_reminder_days,
                status
            FROM fssai_licenses
            WHERE status = 'Active'
            AND reminder_ignored = FALSE
            ORDER BY validity ASC
        """)
        
        result = db.execute(query)
        licenses = result.mappings().all()
        
        licenses_to_remind = []
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        for license in licenses:
            try:
                # Parse validity date
                validity_date = self.parse_date(license['validity'])
                days_until_expiry = (validity_date - today).days
                
                # Skip if already expired
                if days_until_expiry < 0:
                    continue
                
                # Check if reminder was already sent today
                last_sent = license['last_reminder_sent']
                if last_sent and last_sent.date() == today.date():
                    continue
                
                # Parse final_reminder_days - now it's an integer
                final_day_sent = license['final_reminder_days'] or 0
                
                # Determine if reminder should be sent
                should_send = False
                reminder_type = "initial"
                
                # NEW LOGIC: Daily reminders starting 5 days before expiry
                if days_until_expiry <= 5 and days_until_expiry >= 1:
                    should_send = True
                    if days_until_expiry == 1:
                        reminder_type = "final_1"
                    elif days_until_expiry == 2:
                        reminder_type = "final_2"
                    elif days_until_expiry == 3:
                        reminder_type = "final_3"
                    elif days_until_expiry == 4:
                        reminder_type = "final_4"
                    elif days_until_expiry == 5:
                        reminder_type = "final_5"
                else:
                    # Check initial reminder based on "remind_me_in" (for early warnings)
                    remind_days = self.parse_remind_me_in(license['remind_me_in'])
                    
                    # Send initial reminder if we're at the reminder threshold
                    # and haven't sent any reminder yet
                    if days_until_expiry == remind_days and license['reminders_sent_count'] == 0:
                        should_send = True
                        reminder_type = "initial"
                
                if should_send:
                    licenses_to_remind.append({
                        'id': license['id'],
                        'license_no': license['license_no'],
                        'company_name': license['company_name'],
                        'validity': license['validity'],
                        'days_until_expiry': days_until_expiry,
                        'reminder_type': reminder_type
                    })
            
            except Exception as e:
                print(f"Error processing license {license['license_no']}: {str(e)}")
                continue
        
        return licenses_to_remind
    
    def send_reminder(self, license_data: Dict, db: Session) -> bool:
        """Send reminder via email and WhatsApp, then update database"""
        try:
            # Send email
            email_success = email_service.send_reminder_email(
                license_no=license_data['license_no'],
                company_name=license_data['company_name'],
                validity_date=license_data['validity'],
                days_until_expiry=license_data['days_until_expiry'],
                license_id=license_data['id'],
                reminder_type=license_data['reminder_type']
            )
            
            # Send WhatsApp
            whatsapp_success = whatsapp_service.send_reminder_whatsapp(
                license_no=license_data['license_no'],
                company_name=license_data['company_name'],
                validity_date=license_data['validity'],
                days_until_expiry=license_data['days_until_expiry'],
                reminder_type=license_data['reminder_type']
            )
            
            # Consider success if at least one channel works
            success = email_success or whatsapp_success
            
            if success:
                # Update database
                reminder_type = license_data['reminder_type']
                
                # Set final_reminder_days to the specific day marker
                final_day_marker = 0
                if reminder_type == "final_1":
                    final_day_marker = 1
                elif reminder_type == "final_2":
                    final_day_marker = 2
                elif reminder_type == "final_3":
                    final_day_marker = 3
                elif reminder_type == "final_4":
                    final_day_marker = 4
                elif reminder_type == "final_5":
                    final_day_marker = 5
                
                update_query = text("""
                    UPDATE fssai_licenses
                    SET 
                        last_reminder_sent = NOW(),
                        reminders_sent_count = reminders_sent_count + 1,
                        final_reminder_days = :final_day
                    WHERE id = :license_id
                """)
                
                db.execute(update_query, {
                    'license_id': license_data['id'],
                    'final_day': final_day_marker
                })
                db.commit()
                
                return True
            
            return False
            
        except Exception as e:
            print(f"Error sending reminder for license {license_data['license_no']}: {str(e)}")
            db.rollback()
            return False
    
    def run(self, db: Session) -> Dict[str, int]:
        """
        Run the reminder scheduler
        
        Returns:
            Dict with statistics: {'checked': int, 'sent': int, 'failed': int}
        """
        print(f"\n{'='*60}")
        print(f"Running License Reminder Scheduler")
        print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*60}\n")
        
        # Get licenses needing reminders
        licenses_to_remind = self.get_licenses_needing_reminder(db)
        
        stats = {
            'checked': len(licenses_to_remind),
            'sent': 0,
            'failed': 0
        }
        
        print(f"Found {stats['checked']} license(s) needing reminders\n")
        
        # Send reminders
        for license_data in licenses_to_remind:
            print(f"Processing: {license_data['license_no']} - {license_data['company_name']}")
            print(f"  Expires in: {license_data['days_until_expiry']} days")
            print(f"  Type: {license_data['reminder_type']}")
            
            success = self.send_reminder(license_data, db)
            
            if success:
                stats['sent'] += 1
                print(f"  Status: ✓ Sent\n")
            else:
                stats['failed'] += 1
                print(f"  Status: ✗ Failed\n")
        
        print(f"{'='*60}")
        print(f"Summary: {stats['sent']} sent, {stats['failed']} failed")
        print(f"{'='*60}\n")
        
        return stats


# Singleton instance
reminder_scheduler = LicenseReminderScheduler()
