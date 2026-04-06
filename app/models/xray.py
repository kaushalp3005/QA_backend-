"""
X-Ray Detection SQLAlchemy Models
Includes main data table and audit/history table
"""

from sqlalchemy import (
    Column, Integer, String, Boolean, Text, DateTime,
    ForeignKey
)
from sqlalchemy.sql import func
from app.core.database import engine
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class XRayData(Base):
    """X-Ray Detection Check Record Table"""
    __tablename__ = 'xray_data'

    id = Column(Integer, primary_key=True, index=True)

    # Batch Information
    date = Column(String(20), nullable=False, index=True)
    time = Column(String(10), nullable=False)

    # Product Details
    product_name = Column(String(255), nullable=False, index=True)
    batch_no = Column(String(100), nullable=False, index=True)

    # Sensitivity Checks
    ss316 = Column(Boolean, default=False)
    ceramic = Column(Boolean, default=False)
    soda_lime_glass = Column(Boolean, default=False)

    # Corrective Actions
    action_on_xray = Column(Text, nullable=True)
    action_on_product_passed = Column(Text, nullable=True)

    # Sign-offs
    calibrated_monitored_by = Column(String(255), nullable=True)
    verified_by = Column(String(255), nullable=True, index=True)

    # Additional
    remarks = Column(Text, nullable=True)

    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<XRayData(id={self.id}, batch_no={self.batch_no}, product_name={self.product_name})>"


class XRayDataAudit(Base):
    """Audit/History Table for X-Ray Records"""
    __tablename__ = 'xray_data_audit'

    audit_id = Column(Integer, primary_key=True, index=True)
    xray_id = Column(Integer, ForeignKey('xray_data.id', ondelete='CASCADE'), nullable=False, index=True)
    action = Column(String(50), nullable=False)  # INSERT, UPDATE, DELETE
    changed_by = Column(String(255), nullable=True)
    changed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    old_values = Column(Text, nullable=True)  # JSON
    new_values = Column(Text, nullable=True)  # JSON

    def __repr__(self):
        return f"<XRayDataAudit(xray_id={self.xray_id}, action={self.action})>"


# Auto-create tables on import
Base.metadata.create_all(bind=engine)
