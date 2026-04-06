from sqlalchemy import Column, Integer, String, DateTime, ARRAY, Date, Text, Boolean, JSON
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class FSSAILicense(Base):
    __tablename__ = "fssai_licenses"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String(255), nullable=False)
    location = Column(Text, nullable=False)
    license_no = Column(String(50), unique=True, nullable=False, index=True)
    validity = Column(String(50), nullable=False)
    type = Column(String(20), nullable=False)  # Central or State
    status = Column(String(20), default='Active')  # Active or Surrender
    business_types = Column(ARRAY(String), default=[])
    issuing_authority = Column(String(255), nullable=True)
    remind_me_in = Column(String(50), nullable=True)  # "5 days", "15 days", "30 days", "2 months"
    
    # Reminder tracking columns
    last_reminder_sent = Column(DateTime(timezone=True), nullable=True)
    reminder_ignored = Column(Boolean, default=False)
    reminder_ignored_at = Column(DateTime(timezone=True), nullable=True)
    reminders_sent_count = Column(Integer, default=0)
    final_reminder_days = Column(JSON, default=[])  # Track which final reminders (10,5,1) were sent
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

