"""
Migration: Create X-Ray Detection Table
Auto-creates PostgreSQL table when first X-Ray record is saved
"""

from sqlalchemy import (
    Column, String, Date, Time, Boolean, Text, DateTime,
    UUID, func, ForeignKey, event, create_engine
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session
from datetime import datetime
import uuid

Base = declarative_base()


class XRayData(Base):
    """X-Ray Detection Check Record Table"""
    __tablename__ = 'xray_data'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Batch Information
    date = Column(Date, nullable=False, index=True)
    time = Column(Time, nullable=False)
    entry_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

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
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by = Column(String(255), nullable=True)
    company_id = Column(String(100), nullable=True)

    def __repr__(self):
        return f"<XRayData(id={self.id}, batch_no={self.batch_no}, product_name={self.product_name})>"


class XRayDataAudit(Base):
    """Audit/History Table for X-Ray Records"""
    __tablename__ = 'xray_data_audit'

    audit_id = Column(String(100), primary_key=True, default=lambda: str(uuid.uuid4()))
    xray_id = Column(UUID(as_uuid=True), ForeignKey('xray_data.id', ondelete='CASCADE'), nullable=False, index=True)
    action = Column(String(50), nullable=False)  # INSERT, UPDATE, DELETE
    changed_by = Column(String(255), nullable=True)
    changed_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    old_values = Column(Text, nullable=True)  # JSON
    new_values = Column(Text, nullable=True)  # JSON

    def __repr__(self):
        return f"<XRayDataAudit(xray_id={self.xray_id}, action={self.action})>"


def create_indexes(connection):
    """Create all indexes"""
    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_xray_date ON xray_data(date DESC)",
        "CREATE INDEX IF NOT EXISTS idx_xray_batch_no ON xray_data(batch_no)",
        "CREATE INDEX IF NOT EXISTS idx_xray_product_name ON xray_data(product_name)",
        "CREATE INDEX IF NOT EXISTS idx_xray_timestamp ON xray_data(entry_timestamp DESC)",
        "CREATE INDEX IF NOT EXISTS idx_xray_created_at ON xray_data(created_at DESC)",
        "CREATE INDEX IF NOT EXISTS idx_xray_verified_by ON xray_data(verified_by)",
        "CREATE INDEX IF NOT EXISTS idx_xray_sensitivities ON xray_data(ss316, ceramic, soda_lime_glass) WHERE ss316 = TRUE OR ceramic = TRUE OR soda_lime_glass = TRUE",
        "CREATE INDEX IF NOT EXISTS idx_xray_audit_id ON xray_data_audit(xray_id)",
        "CREATE INDEX IF NOT EXISTS idx_xray_audit_timestamp ON xray_data_audit(changed_at DESC)",
    ]

    for index_sql in indexes:
        try:
            connection.execute(index_sql)
            print(f"  Index created: {index_sql.split('ON')[1].split('(')[0].strip()}")
        except Exception as e:
            print(f"  Index already exists or error: {str(e)[:50]}")


def create_trigger(connection):
    """Create trigger for automatic timestamp update"""
    trigger_sql = """
    CREATE OR REPLACE FUNCTION update_xray_data_timestamp()
    RETURNS TRIGGER AS $$
    BEGIN
        NEW.updated_at = NOW();
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """

    drop_trigger = """
    DROP TRIGGER IF EXISTS trigger_update_xray_data_timestamp ON xray_data;
    """

    create_trigger = """
    CREATE TRIGGER trigger_update_xray_data_timestamp
    BEFORE UPDATE ON xray_data
    FOR EACH ROW
    EXECUTE FUNCTION update_xray_data_timestamp();
    """

    try:
        connection.execute(drop_trigger)
        connection.execute(trigger_sql)
        connection.execute(create_trigger)
        print("  Trigger created: update_xray_data_timestamp")
    except Exception as e:
        print(f"  Trigger error: {str(e)[:50]}")


def create_view(connection):
    """Create formatted view for easy querying"""
    view_sql = """
    CREATE OR REPLACE VIEW vw_xray_records AS
    SELECT
        id,
        TO_CHAR(date, 'DD/MM/YYYY') as formatted_date,
        date,
        time,
        product_name,
        batch_no,
        CASE WHEN ss316 THEN 'Y' ELSE '' END as ss316_check,
        CASE WHEN ceramic THEN 'Y' ELSE '' END as ceramic_check,
        CASE WHEN soda_lime_glass THEN 'Y' ELSE '' END as soda_lime_glass_check,
        action_on_xray,
        action_on_product_passed,
        calibrated_monitored_by,
        verified_by,
        remarks,
        entry_timestamp,
        created_at,
        created_by
    FROM xray_data
    ORDER BY entry_timestamp DESC;
    """

    try:
        connection.execute(view_sql)
        print("  View created: vw_xray_records")
    except Exception as e:
        print(f"  View error: {str(e)[:50]}")


def init_database(database_url: str):
    """Initialize database and create all tables"""
    try:
        engine = create_engine(database_url, echo=False)

        print("\nInitializing X-Ray Database...")
        print("=" * 50)

        # Create all tables
        Base.metadata.create_all(engine)
        print("  Tables created: xray_data, xray_data_audit")

        # Create indexes, triggers, and views
        with engine.connect() as connection:
            connection.execute("BEGIN")
            try:
                create_indexes(connection)
                create_trigger(connection)
                create_view(connection)
                connection.execute("COMMIT")
                print("\n  Database initialization complete!")
            except Exception as e:
                connection.execute("ROLLBACK")
                print(f"\n  Error during initialization: {e}")
                raise

        return True

    except Exception as e:
        print(f"\n  Database initialization failed: {e}")
        return False


if __name__ == "__main__":
    import os

    # Get database URL from environment
    DATABASE_URL = os.getenv(
        'DATABASE_URL',
        'postgresql://postgres:password@localhost:5432/your_db'
    )

    init_database(DATABASE_URL)
