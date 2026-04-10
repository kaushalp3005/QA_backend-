from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class MDRecord(Base):
    __tablename__ = "md_records"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(String(20), unique=True, nullable=False, index=True)
    entry_date = Column(String(20), nullable=False, index=True)
    entry_time = Column(String(10), nullable=False)
    identification_no = Column(String(50), nullable=False)
    location = Column(String(255), nullable=True)
    customer_name = Column(String(255), nullable=True)
    batch_lot_no = Column(String(100), nullable=True)
    calibrated_by = Column(String(255), nullable=False)
    verified_by = Column(String(255), nullable=False)
    status = Column(String(50), nullable=True)
    remarks = Column(Text, nullable=True)
    entry_count = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    entries = relationship("MDEntry", back_populates="record", cascade="all, delete-orphan")


class MDEntry(Base):
    __tablename__ = "md_entry"

    id = Column(Integer, primary_key=True, index=True)
    record_id = Column(Integer, ForeignKey("md_records.id", ondelete="CASCADE"), nullable=False, index=True)
    entry_date = Column(String(20), nullable=False)
    entry_time = Column(String(10), nullable=False)
    identification_no = Column(String(50), nullable=False)
    location = Column(String(255), nullable=True)
    machine_details = Column(String(100), nullable=True)
    customer_name = Column(String(255), nullable=True)
    product_name = Column(String(255), nullable=True)
    batch_lot_no = Column(String(100), nullable=True)
    sensitivity_fe = Column(String(50), nullable=True)
    sensitivity_fe_checked = Column(Boolean, default=False)
    sensitivity_nfe = Column(String(50), nullable=True)
    sensitivity_nfe_checked = Column(Boolean, default=False)
    sensitivity_ss = Column(String(50), nullable=True)
    sensitivity_ss_checked = Column(Boolean, default=False)
    corrective_action_on_detector = Column(Text, nullable=True)
    corrective_action_on_product = Column(Text, nullable=True)
    calibrated_by = Column(String(255), nullable=False)
    verified_by = Column(String(255), nullable=False)
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    record = relationship("MDRecord", back_populates="entries")


# ── A185 warehouse tables ─────────────────────────────────────────────────────

class MDRecord185(Base):
    __tablename__ = "md_records_185"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(String(20), unique=True, nullable=False, index=True)
    entry_date = Column(String(20), nullable=False, index=True)
    entry_time = Column(String(10), nullable=False)
    identification_no = Column(String(50), nullable=False)
    location = Column(String(255), nullable=True)
    customer_name = Column(String(255), nullable=True)
    batch_lot_no = Column(String(100), nullable=True)
    calibrated_by = Column(String(255), nullable=False)
    verified_by = Column(String(255), nullable=False)
    status = Column(String(50), nullable=True)
    remarks = Column(Text, nullable=True)
    entry_count = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    entries = relationship("MDEntry185", back_populates="record", cascade="all, delete-orphan")


class MDEntry185(Base):
    __tablename__ = "md_entry_185"

    id = Column(Integer, primary_key=True, index=True)
    record_id = Column(Integer, ForeignKey("md_records_185.id", ondelete="CASCADE"), nullable=False, index=True)
    entry_date = Column(String(20), nullable=False)
    entry_time = Column(String(10), nullable=False)
    identification_no = Column(String(50), nullable=False)
    location = Column(String(255), nullable=True)
    machine_details = Column(String(100), nullable=True)
    customer_name = Column(String(255), nullable=True)
    product_name = Column(String(255), nullable=True)
    batch_lot_no = Column(String(100), nullable=True)
    sensitivity_fe = Column(String(50), nullable=True)
    sensitivity_fe_checked = Column(Boolean, default=False)
    sensitivity_nfe = Column(String(50), nullable=True)
    sensitivity_nfe_checked = Column(Boolean, default=False)
    sensitivity_ss = Column(String(50), nullable=True)
    sensitivity_ss_checked = Column(Boolean, default=False)
    corrective_action_on_detector = Column(Text, nullable=True)
    corrective_action_on_product = Column(Text, nullable=True)
    calibrated_by = Column(String(255), nullable=False)
    verified_by = Column(String(255), nullable=False)
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    record = relationship("MDRecord185", back_populates="entries")
