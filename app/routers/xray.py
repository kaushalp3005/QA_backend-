"""
X-Ray Detection API Endpoints
Routes for creating, reading, updating, and deleting X-Ray records
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import date, datetime
import logging

from app.core.database import get_db
from app.models.xray import XRayData
from app.schemas.xray import XRayRecordCreate, XRayRecordUpdate, XRayRecordResponse, XRayRecordListResponse, XRayRecordDateResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/xray", tags=["xray"])


@router.post("/", response_model=XRayRecordResponse)
async def create_xray_record(
    record: XRayRecordCreate,
    db: Session = Depends(get_db)
):
    """Create a new X-Ray detection record"""
    try:
        db_record = XRayData(
            date=record.date,
            time=record.time,
            product_name=record.product_name,
            batch_no=record.batch_no,
            ss316=record.ss316,
            ceramic=record.ceramic,
            soda_lime_glass=record.soda_lime_glass,
            action_on_xray=record.action_on_xray or "",
            action_on_product_passed=record.action_on_product_passed or "",
            calibrated_monitored_by=record.calibrated_monitored_by or "",
            verified_by=record.verified_by or "",
            remarks=record.remarks or "",
        )

        db.add(db_record)
        db.commit()
        db.refresh(db_record)

        return db_record

    except Exception as e:
        db.rollback()
        logger.error(f"Error creating X-Ray record: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create X-Ray record: {str(e)}")


@router.get("/", response_model=XRayRecordListResponse)
async def get_all_xray_records(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
):
    """Get all X-Ray detection records with pagination"""
    try:
        total = db.query(XRayData).count()
        records = (
            db.query(XRayData)
            .order_by(desc(XRayData.created_at))
            .offset(skip)
            .limit(limit)
            .all()
        )

        return {
            "total": total,
            "skip": skip,
            "limit": limit,
            "records": records,
        }
    except Exception as e:
        logger.error(f"Error fetching X-Ray records: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch records: {str(e)}")


@router.get("/stats/summary")
async def get_xray_summary(
    db: Session = Depends(get_db),
    days: int = Query(7, ge=1, le=365),
):
    """Get X-Ray statistics summary"""
    try:
        from datetime import timedelta
        from sqlalchemy import func

        cutoff_date = (date.today() - timedelta(days=days)).isoformat()

        stats = db.query(
            func.count(XRayData.id).label("total_checks"),
            func.count(func.distinct(XRayData.batch_no)).label("unique_batches"),
            func.count(func.distinct(XRayData.product_name)).label("unique_products"),
            func.count(func.distinct(XRayData.verified_by)).label("verifiers"),
        ).filter(XRayData.date >= cutoff_date).first()

        return {
            "days": days,
            "total_checks": stats.total_checks or 0,
            "unique_batches": stats.unique_batches or 0,
            "unique_products": stats.unique_products or 0,
            "verifiers": stats.verifiers or 0,
        }

    except Exception as e:
        logger.error(f"Error generating X-Ray summary: {e}")
        raise HTTPException(status_code=500, detail=f"Error generating summary: {str(e)}")


@router.get("/{record_id}", response_model=XRayRecordResponse)
async def get_xray_record(
    record_id: int,
    db: Session = Depends(get_db)
):
    """Get a specific X-Ray record by ID"""
    record = db.query(XRayData).filter(XRayData.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="X-Ray record not found")
    return record


@router.get("/date/{check_date}", response_model=XRayRecordDateResponse)
async def get_xray_records_by_date(
    check_date: str,
    db: Session = Depends(get_db),
):
    """Get X-Ray records by specific date (YYYY-MM-DD)"""
    try:
        records = (
            db.query(XRayData)
            .filter(XRayData.date == check_date)
            .order_by(desc(XRayData.time))
            .all()
        )

        return {
            "date": check_date,
            "count": len(records),
            "records": records,
        }

    except Exception as e:
        logger.error(f"Error fetching X-Ray records by date: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching records: {str(e)}")


@router.put("/{record_id}", response_model=XRayRecordResponse)
async def update_xray_record(
    record_id: int,
    record_update: XRayRecordUpdate,
    db: Session = Depends(get_db)
):
    """Update an X-Ray detection record"""
    try:
        db_record = db.query(XRayData).filter(XRayData.id == record_id).first()

        if not db_record:
            raise HTTPException(status_code=404, detail="X-Ray record not found")

        update_data = record_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_record, field, value)

        db.commit()
        db.refresh(db_record)

        return db_record

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error updating X-Ray record: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update record: {str(e)}")


@router.delete("/{record_id}")
async def delete_xray_record(
    record_id: int,
    db: Session = Depends(get_db)
):
    """Delete an X-Ray detection record"""
    record = db.query(XRayData).filter(XRayData.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="X-Ray record not found")

    try:
        db.delete(record)
        db.commit()
        return {
            "message": "X-Ray record deleted successfully",
            "id": record_id,
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting X-Ray record: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete record: {str(e)}")
