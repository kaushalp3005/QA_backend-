from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class VendorCOA(Base):
    __tablename__ = "vendor_coa"

    id = Column(Integer, primary_key=True, index=True)
    vendor_name = Column(String(255), nullable=False, index=True)
    lot_batch_number = Column(String(100), nullable=False, index=True)
    item_name = Column(String(255), nullable=False, index=True)
    item_subcategory = Column(String(255), nullable=False)
    item_type = Column(String(10), nullable=True)
    date = Column(String(20), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_url = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
