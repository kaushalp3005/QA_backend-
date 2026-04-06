import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Optional
import os
from jinja2 import Template
from app.core.config import settings

class EmailService:
    """Email service for sending license reminders"""
    
    def __init__(self):
        self.smtp_host = settings.smtp_host or settings.smtp_server
        self.smtp_port = settings.smtp_port
        self.smtp_user = settings.smtp_user or settings.smtp_username
        self.smtp_password = settings.smtp_password
        self.from_email = settings.from_email or settings.email_from
        self.recipient_emails = ["pragati.vishe@candorfoods.in", "loharshubham31@gmail.com"]
        
    def send_reminder_email(
        self,
        license_no: str,
        company_name: str,
        validity_date: str,
        days_until_expiry: int,
        license_id: int,
        reminder_type: str = "initial"
    ) -> bool:
        """
        Send license expiry reminder email
        
        Args:
            license_no: FSSAI License number
            company_name: Company name
            validity_date: Validity date in DD/MM/YYYY format
            days_until_expiry: Number of days until license expires
            license_id: Database ID of the license
            reminder_type: Type of reminder (initial, final_10, final_5, final_1)
        
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = self._get_subject(license_no, days_until_expiry, reminder_type)
            msg['From'] = self.from_email
            msg['To'] = ", ".join(self.recipient_emails)
            
            # Create HTML content
            html_content = self._create_email_template(
                license_no=license_no,
                company_name=company_name,
                validity_date=validity_date,
                days_until_expiry=days_until_expiry,
                license_id=license_id,
                reminder_type=reminder_type
            )
            
            # Attach HTML content
            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)
            
            # Send email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            print(f"✓ Reminder email sent for license {license_no} ({days_until_expiry} days remaining)")
            return True
            
        except Exception as e:
            print(f"✗ Failed to send email for license {license_no}: {str(e)}")
            return False
    
    def _get_subject(self, license_no: str, days_until_expiry: int, reminder_type: str) -> str:
        """Generate email subject based on reminder type"""
        if reminder_type == "final_1":
            return f"🚨 URGENT: License {license_no} Expires Tomorrow!"
        elif reminder_type == "final_2":
            return f"🚨 URGENT: License {license_no} Expires in 2 Days!"
        elif reminder_type == "final_3":
            return f"⚠️ IMPORTANT: License {license_no} Expires in 3 Days"
        elif reminder_type == "final_4":
            return f"⚠️ IMPORTANT: License {license_no} Expires in 4 Days"
        elif reminder_type == "final_5":
            return f"⚠️ IMPORTANT: License {license_no} Expires in 5 Days"
        else:
            return f"🔔 Reminder: License {license_no} Expires in {days_until_expiry} Days"
    
    def _create_email_template(
        self,
        license_no: str,
        company_name: str,
        validity_date: str,
        days_until_expiry: int,
        license_id: int,
        reminder_type: str
    ) -> str:
        """Create HTML email template"""
        
        # Determine urgency level and styling
        if days_until_expiry <= 1:
            urgency_class = "critical"
            urgency_text = "CRITICAL - EXPIRES TOMORROW!"
            urgency_color = "#dc2626"
        elif days_until_expiry <= 5:
            urgency_class = "high"
            urgency_text = "HIGH PRIORITY"
            urgency_color = "#ea580c"
        elif days_until_expiry <= 10:
            urgency_class = "medium"
            urgency_text = "ACTION REQUIRED"
            urgency_color = "#f59e0b"
        else:
            urgency_class = "normal"
            urgency_text = "UPCOMING RENEWAL"
            urgency_color = "#3b82f6"
        
        # Base URL for ignore button (update with your actual domain)
        base_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
        ignore_url = f"{base_url}/ignore-reminder?id={license_id}"
        
        template = Template("""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            margin: 0;
            padding: 0;
            background-color: #f5f5f5;
        }
        .email-container {
            max-width: 600px;
            margin: 20px auto;
            background: #ffffff;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .header {
            background: linear-gradient(135deg, {{ urgency_color }} 0%, #1e40af 100%);
            color: white;
            padding: 30px 20px;
            text-align: center;
        }
        .header h1 {
            margin: 0;
            font-size: 24px;
            font-weight: 600;
        }
        .urgency-badge {
            display: inline-block;
            background: rgba(255, 255, 255, 0.2);
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
            margin-top: 10px;
            letter-spacing: 1px;
        }
        .content {
            padding: 30px;
        }
        .alert-box {
            background: #fef3c7;
            border-left: 4px solid {{ urgency_color }};
            padding: 15px;
            margin: 20px 0;
            border-radius: 4px;
        }
        .alert-box.critical {
            background: #fee2e2;
            border-color: #dc2626;
        }
        .license-details {
            background: #f9fafb;
            border-radius: 8px;
            padding: 20px;
            margin: 20px 0;
        }
        .detail-row {
            display: flex;
            padding: 10px 0;
            border-bottom: 1px solid #e5e7eb;
        }
        .detail-row:last-child {
            border-bottom: none;
        }
        .detail-label {
            font-weight: 600;
            color: #6b7280;
            width: 150px;
        }
        .detail-value {
            color: #111827;
            flex: 1;
        }
        .days-remaining {
            text-align: center;
            padding: 20px;
            margin: 20px 0;
            background: linear-gradient(135deg, {{ urgency_color }} 0%, {{ urgency_color }}dd 100%);
            color: white;
            border-radius: 8px;
        }
        .days-remaining .number {
            font-size: 48px;
            font-weight: 700;
            line-height: 1;
            margin-bottom: 5px;
        }
        .days-remaining .label {
            font-size: 14px;
            opacity: 0.9;
        }
        .button-container {
            text-align: center;
            margin: 30px 0;
        }
        .button {
            display: inline-block;
            padding: 14px 32px;
            margin: 10px;
            text-decoration: none;
            border-radius: 6px;
            font-weight: 600;
            font-size: 16px;
            transition: all 0.3s;
        }
        .button-primary {
            background: #2563eb;
            color: white;
        }
        .button-primary:hover {
            background: #1d4ed8;
        }
        .button-secondary {
            background: #f3f4f6;
            color: #374151;
            border: 1px solid #d1d5db;
        }
        .button-secondary:hover {
            background: #e5e7eb;
        }
        .action-items {
            background: #eff6ff;
            border-radius: 8px;
            padding: 20px;
            margin: 20px 0;
        }
        .action-items h3 {
            color: #1e40af;
            margin-top: 0;
        }
        .action-items ul {
            margin: 10px 0;
            padding-left: 20px;
        }
        .action-items li {
            margin: 8px 0;
            color: #1e3a8a;
        }
        .footer {
            background: #f9fafb;
            padding: 20px;
            text-align: center;
            color: #6b7280;
            font-size: 12px;
            border-top: 1px solid #e5e7eb;
        }
        .footer p {
            margin: 5px 0;
        }
        .reminder-note {
            background: #f0fdf4;
            border: 1px solid #86efac;
            border-radius: 6px;
            padding: 15px;
            margin: 20px 0;
            font-size: 14px;
            color: #166534;
        }
    </style>
</head>
<body>
    <div class="email-container">
        <!-- Header -->
        <div class="header">
            <h1>🔔 FSSAI License Expiry Reminder</h1>
            <div class="urgency-badge">{{ urgency_text }}</div>
        </div>
        
        <!-- Content -->
        <div class="content">
            <!-- Alert Box -->
            <div class="alert-box {{ urgency_class }}">
                <strong>⚠️ Action Required:</strong> 
                {% if days_until_expiry <= 1 %}
                    Your FSSAI license expires <strong>TOMORROW</strong>! Immediate action is required.
                {% elif days_until_expiry <= 5 %}
                    Your FSSAI license expires in just <strong>{{ days_until_expiry }} days</strong>. Please take immediate action.
                {% elif days_until_expiry <= 10 %}
                    Your FSSAI license expires in <strong>{{ days_until_expiry }} days</strong>. Please plan for renewal.
                {% else %}
                    Your FSSAI license will expire in <strong>{{ days_until_expiry }} days</strong>. Please plan for renewal soon.
                {% endif %}
            </div>
            
            <!-- Days Remaining Counter -->
            <div class="days-remaining">
                <div class="number">{{ days_until_expiry }}</div>
                <div class="label">DAYS UNTIL EXPIRY</div>
            </div>
            
            <!-- License Details -->
            <div class="license-details">
                <h3 style="margin-top: 0; color: #111827;">📄 License Details</h3>
                <div class="detail-row">
                    <div class="detail-label">License Number:</div>
                    <div class="detail-value"><strong>{{ license_no }}</strong></div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Company Name:</div>
                    <div class="detail-value">{{ company_name }}</div>
                </div>
                <div class="detail-row">
                    <div class="detail-label">Expiry Date:</div>
                    <div class="detail-value"><strong style="color: {{ urgency_color }};">{{ validity_date }}</strong></div>
                </div>
            </div>
            
            <!-- Action Items -->
            <div class="action-items">
                <h3>📋 Action Items:</h3>
                <ul>
                    <li><strong>Review</strong> license renewal requirements</li>
                    <li><strong>Prepare</strong> necessary documentation</li>
                    <li><strong>Submit</strong> renewal application to FSSAI</li>
                    <li><strong>Track</strong> application status</li>
                    <li><strong>Update</strong> system once renewed</li>
                </ul>
            </div>
            
            <!-- Buttons -->
            <div class="button-container">
                <a href="{{ ignore_url }}" class="button button-secondary">
                    ✓ Already Updated - Ignore Reminder
                </a>
            </div>
            
            <!-- Reminder Note -->
            <div class="reminder-note">
                <strong>📅 Automatic Reminders:</strong><br>
                {% if reminder_type == 'initial' %}
                    You will receive additional reminders at 10 days, 5 days, and 1 day before expiry if this license is not renewed.
                {% elif reminder_type == 'final_10' %}
                    You will receive additional reminders at 5 days and 1 day before expiry if this license is not renewed.
                {% elif reminder_type == 'final_5' %}
                    You will receive a final reminder 1 day before expiry if this license is not renewed.
                {% else %}
                    This is your final reminder. The license expires tomorrow!
                {% endif %}
            </div>
        </div>
        
        <!-- Footer -->
        <div class="footer">
            <p><strong>Candor Foods - License Management System</strong></p>
            <p>This is an automated reminder. Please do not reply to this email.</p>
            <p>For support, contact your system administrator.</p>
            <p style="margin-top: 15px; color: #9ca3af;">
                Sent on {{ current_date }}
            </p>
        </div>
    </div>
</body>
</html>
        """)
        
        return template.render(
            license_no=license_no,
            company_name=company_name,
            validity_date=validity_date,
            days_until_expiry=days_until_expiry,
            urgency_text=urgency_text,
            urgency_color=urgency_color,
            urgency_class=urgency_class,
            ignore_url=ignore_url,
            reminder_type=reminder_type,
            current_date=datetime.now().strftime("%B %d, %Y at %I:%M %p")
        )


    def send_complaint_created_notification(
        self,
        complaint_id: str,
        complaint_type: str,
        customer_name: str,
        company_code: str,
        created_by: str
    ) -> bool:
        """Send notification when a new complaint is created"""
        try:
            # Get frontend URL from environment or use default
            frontend_url = os.getenv("FRONTEND_URL", "https://qa-system.netlify.app")
            # Create link to specific complaint using complaint_id string
            complaint_link = f"{frontend_url}/complaints/{complaint_id}"
            
            # Notification recipients
            notification_recipients = "yash@candorfoods.in, ai2@candorfoods.in"
            
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"New Complaint Created - {complaint_id}"
            msg['From'] = self.from_email
            msg['To'] = notification_recipients
            
            html_body = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background-color: #4CAF50; color: white; padding: 20px; text-align: center; }}
                    .content {{ background-color: #f9f9f9; padding: 20px; }}
                    table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                    td {{ padding: 10px; border: 1px solid #ddd; }}
                    .label {{ background-color: #f2f2f2; font-weight: bold; }}
                    .button {{ display: inline-block; background-color: #4CAF50; color: white; 
                             padding: 10px 20px; text-decoration: none; border-radius: 5px; 
                             margin-top: 20px; }}
                    .footer {{ text-align: center; color: #666; font-size: 12px; margin-top: 30px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h2>🔔 New Complaint Created</h2>
                    </div>
                    <div class="content">
                        <p>A new complaint has been registered in the QA system.</p>
                        
                        <table>
                            <tr>
                                <td class="label">Complaint ID</td>
                                <td>{complaint_id}</td>
                            </tr>
                            <tr>
                                <td class="label">Type</td>
                                <td>{complaint_type}</td>
                            </tr>
                            <tr>
                                <td class="label">Customer</td>
                                <td>{customer_name}</td>
                            </tr>
                            <tr>
                                <td class="label">Company</td>
                                <td>{company_code}</td>
                            </tr>
                            <tr>
                                <td class="label">Created By</td>
                                <td>{created_by}</td>
                            </tr>
                        </table>
                        
                        <a href="{complaint_link}" class="button">
                            View Complaint
                        </a>
                    </div>
                    <div class="footer">
                        <p>This is an automated notification from Candor Foods QA System.</p>
                        <p>Sent on {datetime.now().strftime("%B %d, %Y at %I:%M %p")}</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html_body, 'html'))
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            return True
        except Exception as e:
            print(f"Failed to send complaint notification: {str(e)}")
            return False

    def send_rca_created_notification(
        self,
        rca_id: int,
        complaint_id: str,
        root_cause: str,
        company_code: str,
        created_by: str
    ) -> bool:
        """Send notification when RCA is created against a complaint"""
        try:
            # Get frontend URL from environment or use default
            frontend_url = os.getenv("FRONTEND_URL", "https://qa-system.netlify.app")
            # Create link to specific RCA using numeric ID
            rca_link = f"{frontend_url}/rca-capa/{rca_id}"
            
            # Notification recipients
            notification_recipients = "yash@candorfoods.in, ai2@candorfoods.in"
            
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"RCA Created for Complaint {complaint_id}"
            msg['From'] = self.from_email
            msg['To'] = notification_recipients
            
            html_body = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background-color: #2196F3; color: white; padding: 20px; text-align: center; }}
                    .content {{ background-color: #f9f9f9; padding: 20px; }}
                    table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                    td {{ padding: 10px; border: 1px solid #ddd; }}
                    .label {{ background-color: #f2f2f2; font-weight: bold; }}
                    .button {{ display: inline-block; background-color: #2196F3; color: white; 
                             padding: 10px 20px; text-decoration: none; border-radius: 5px; 
                             margin-top: 20px; }}
                    .footer {{ text-align: center; color: #666; font-size: 12px; margin-top: 30px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h2>📊 Root Cause Analysis Created</h2>
                    </div>
                    <div class="content">
                        <p>An RCA has been created for complaint <strong>{complaint_id}</strong>.</p>
                        
                        <table>
                            <tr>
                                <td class="label">RCA ID</td>
                                <td>{rca_id}</td>
                            </tr>
                            <tr>
                                <td class="label">Complaint ID</td>
                                <td>{complaint_id}</td>
                            </tr>
                            <tr>
                                <td class="label">Root Cause</td>
                                <td>{root_cause}</td>
                            </tr>
                            <tr>
                                <td class="label">Company</td>
                                <td>{company_code}</td>
                            </tr>
                            <tr>
                                <td class="label">Created By</td>
                                <td>{created_by}</td>
                            </tr>
                        </table>
                        
                        <a href="{rca_link}" class="button">
                            View RCA
                        </a>
                    </div>
                    <div class="footer">
                        <p>This is an automated notification from Candor Foods QA System.</p>
                        <p>Sent on {datetime.now().strftime("%B %d, %Y at %I:%M %p")}</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html_body, 'html'))
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            return True
        except Exception as e:
            print(f"Failed to send RCA notification: {str(e)}")
            return False

    def send_fishbone_created_notification(
        self,
        fishbone_id: int,
        complaint_id: str,
        company_code: str,
        created_by: str
    ) -> bool:
        """Send notification when Fishbone analysis is created against a complaint"""
        try:
            # Get frontend URL from environment or use default
            frontend_url = os.getenv("FRONTEND_URL", "https://qa-system.netlify.app")
            # Create link to specific Fishbone using numeric ID
            fishbone_link = f"{frontend_url}/fishbone/{fishbone_id}"
            
            # Notification recipients
            notification_recipients = "yash@candorfoods.in, ai2@candorfoods.in"
            
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"Fishbone Analysis Created for Complaint {complaint_id}"
            msg['From'] = self.from_email
            msg['To'] = notification_recipients
            
            html_body = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                    .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                    .header {{ background-color: #FF9800; color: white; padding: 20px; text-align: center; }}
                    .content {{ background-color: #f9f9f9; padding: 20px; }}
                    table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                    td {{ padding: 10px; border: 1px solid #ddd; }}
                    .label {{ background-color: #f2f2f2; font-weight: bold; }}
                    .button {{ display: inline-block; background-color: #FF9800; color: white; 
                             padding: 10px 20px; text-decoration: none; border-radius: 5px; 
                             margin-top: 20px; }}
                    .footer {{ text-align: center; color: #666; font-size: 12px; margin-top: 30px; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <div class="header">
                        <h2>🐟 Fishbone Analysis Created</h2>
                    </div>
                    <div class="content">
                        <p>A Fishbone analysis has been created for complaint <strong>{complaint_id}</strong>.</p>
                        
                        <table>
                            <tr>
                                <td class="label">Fishbone ID</td>
                                <td>{fishbone_id}</td>
                            </tr>
                            <tr>
                                <td class="label">Complaint ID</td>
                                <td>{complaint_id}</td>
                            </tr>
                            <tr>
                                <td class="label">Company</td>
                                <td>{company_code}</td>
                            </tr>
                            <tr>
                                <td class="label">Created By</td>
                                <td>{created_by}</td>
                            </tr>
                        </table>
                        
                        <a href="{fishbone_link}" class="button">
                            View Fishbone Analysis
                        </a>
                    </div>
                    <div class="footer">
                        <p>This is an automated notification from Candor Foods QA System.</p>
                        <p>Sent on {datetime.now().strftime("%B %d, %Y at %I:%M %p")}</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html_body, 'html'))
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            return True
        except Exception as e:
            print(f"Failed to send Fishbone notification: {str(e)}")
            return False


# Singleton instance
email_service = EmailService()
