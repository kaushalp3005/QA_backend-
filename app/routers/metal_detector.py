from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc
import logging
from typing import Literal

from app.core.database import get_db
from app.middleware.auth import get_current_user
from app.models.metal_detector import MDRecord, MDEntry, MDRecord185, MDEntry185
from app.schemas.metal_detector import (
    MDCreateRequest,
    MDSingleEntryRequest,
    MDRecordResponse,
    MDRecordWithEntriesResponse,
    MDRecordListResponse,
    MDRecordUpdate,
    MDEntryUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/metaldetector", tags=["metal-detector"])

AUTHORIZED_EMAIL = "pooja.parkar@candorfoods.in"


def get_models(warehouse: str):
    """Return (RecordModel, EntryModel) based on warehouse selection."""
    if warehouse == "A185":
        return MDRecord185, MDEntry185
    return MDRecord, MDEntry  # W202 default


def require_authorized_user(current_user: dict = Depends(get_current_user)):
    """Only allow pooja.parkar@candorfoods.in to perform edit/delete operations."""
    email = current_user.get("email", "")
    if email != AUTHORIZED_EMAIL:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to perform this action. Only pooja.parkar@candorfoods.in can edit or delete records.",
        )
    return current_user


@router.post("/")
def create_metal_detector_records(
    payload: MDCreateRequest,
    warehouse: str = Query("W202"),
    db: Session = Depends(get_db),
):
    """
    Create a new metal detector batch record with individual entries.
    """
    try:
        RecordModel, EntryModel = get_models(warehouse)
        summary = payload.summaryRecord

        # Create the parent record
        db_record = RecordModel(
            batch_id=payload.baseId,
            entry_date=summary.entry_date,
            entry_time=summary.entry_time,
            identification_no=summary.identification_no,
            location=summary.location,
            customer_name=summary.customer_name,
            batch_lot_no=summary.batch_lot_no,
            calibrated_by=summary.calibrated_by,
            verified_by=summary.verified_by,
            status=summary.status,
            remarks=summary.remarks,
            entry_count=len(payload.entries),
        )
        db.add(db_record)
        db.flush()  # Get the id before inserting entries

        # Create individual entries
        for entry in payload.entries:
            db_entry = EntryModel(
                record_id=db_record.id,
                entry_date=entry.date,
                entry_time=entry.time,
                identification_no=entry.identificationNo,
                location=entry.location,
                machine_details=entry.machineDetails,
                customer_name=entry.customerName,
                product_name=entry.productName,
                batch_lot_no=entry.batchLotNo,
                sensitivity_fe=entry.sensitivityFE,
                sensitivity_fe_checked=entry.sensitivityFEChecked,
                sensitivity_nfe=entry.sensitivityNFE,
                sensitivity_nfe_checked=entry.sensitivityNFEChecked,
                sensitivity_ss=entry.sensitivitySS,
                sensitivity_ss_checked=entry.sensitivitySSChecked,
                corrective_action_on_detector=entry.correctiveActionOnDetector,
                corrective_action_on_product=entry.correctiveActionOnProduct,
                calibrated_by=entry.calibratedBy,
                verified_by=entry.verifiedBy,
                remarks=entry.remarks,
            )
            db.add(db_entry)

        db.commit()
        db.refresh(db_record)

        return {
            "success": True,
            "batch_id": db_record.batch_id,
            "record_id": db_record.id,
            "total_entries": len(payload.entries),
            "message": "Records saved successfully",
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Error creating metal detector records: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to save records: {str(e)}")


@router.post("/entry")
def save_single_entry(
    payload: MDSingleEntryRequest,
    warehouse: str = Query("W202"),
    db: Session = Depends(get_db),
):
    """
    Save a single metal detector entry.
    If record_id is None, creates a new pending parent record first.
    Returns the record_id and entry_id.
    """
    try:
        RecordModel, EntryModel = get_models(warehouse)
        entry = payload.entry
        record_id = payload.record_id

        # If no parent record exists, create one with status='pending'
        if record_id is None:
            from datetime import datetime
            now = datetime.now()
            base_id = f"MD{now.strftime('%Y%m%d%H%M%S')}"

            db_record = RecordModel(
                batch_id=base_id,
                entry_date=entry.date,
                entry_time=entry.time,
                identification_no=entry.identificationNo,
                location=entry.location,
                customer_name=entry.customerName,
                batch_lot_no=entry.batchLotNo,
                calibrated_by=entry.calibratedBy,
                verified_by=entry.verifiedBy,
                status="pending",
                remarks="Entry in progress",
                entry_count=0,
            )
            db.add(db_record)
            db.flush()
            record_id = db_record.id
        else:
            db_record = db.query(RecordModel).filter(RecordModel.id == record_id).first()
            if not db_record:
                raise HTTPException(status_code=404, detail="Record not found")

        # Create the entry
        db_entry = EntryModel(
            record_id=record_id,
            entry_date=entry.date,
            entry_time=entry.time,
            identification_no=entry.identificationNo,
            location=entry.location,
            machine_details=entry.machineDetails,
            customer_name=entry.customerName,
            product_name=entry.productName,
            batch_lot_no=entry.batchLotNo,
            sensitivity_fe=entry.sensitivityFE,
            sensitivity_fe_checked=entry.sensitivityFEChecked,
            sensitivity_nfe=entry.sensitivityNFE,
            sensitivity_nfe_checked=entry.sensitivityNFEChecked,
            sensitivity_ss=entry.sensitivitySS,
            sensitivity_ss_checked=entry.sensitivitySSChecked,
            corrective_action_on_detector=entry.correctiveActionOnDetector,
            corrective_action_on_product=entry.correctiveActionOnProduct,
            calibrated_by=entry.calibratedBy,
            verified_by=entry.verifiedBy,
            remarks=entry.remarks,
        )
        db.add(db_entry)

        # Update entry count on parent record
        db_record.entry_count = db_record.entry_count + 1
        db.commit()
        db.refresh(db_entry)

        return {
            "success": True,
            "record_id": record_id,
            "entry_id": db_entry.id,
            "entry_count": db_record.entry_count,
            "batch_id": db_record.batch_id,
            "message": "Entry saved successfully",
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error saving single entry: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to save entry: {str(e)}")


@router.post("/{record_id}/finalize")
def finalize_record(
    record_id: int,
    warehouse: str = Query("W202"),
    db: Session = Depends(get_db),
):
    """
    Finalize a pending record - marks it as passed/needs_review based on entries.
    """
    try:
        RecordModel, EntryModel = get_models(warehouse)
        record = db.query(RecordModel).filter(RecordModel.id == record_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="Record not found")

        entries = db.query(EntryModel).filter(EntryModel.record_id == record_id).all()
        if not entries:
            raise HTTPException(status_code=400, detail="No entries found for this record")

        # Update summary fields from the first entry
        first_entry = entries[0]
        record.entry_date = first_entry.entry_date
        record.entry_time = first_entry.entry_time
        record.identification_no = first_entry.identification_no
        record.location = first_entry.location
        record.customer_name = first_entry.customer_name
        record.batch_lot_no = first_entry.batch_lot_no
        record.calibrated_by = first_entry.calibrated_by
        record.verified_by = first_entry.verified_by
        record.entry_count = len(entries)
        record.remarks = f"Batch of {len(entries)} entries"

        # Determine status based on all entries
        all_passed = all(
            e.sensitivity_fe_checked and e.sensitivity_nfe_checked and e.sensitivity_ss_checked
            for e in entries
        )
        record.status = "passed" if all_passed else "needs_review"

        db.commit()

        return {
            "success": True,
            "record_id": record.id,
            "batch_id": record.batch_id,
            "status": record.status,
            "total_entries": len(entries),
            "message": "Record finalized successfully",
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error finalizing record: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to finalize record: {str(e)}")


@router.post("/{record_id}/cancel")
def cancel_pending_record(
    record_id: int,
    warehouse: str = Query("W202"),
    db: Session = Depends(get_db),
):
    """
    Cancel and delete a pending record.
    Only works if the record is in 'pending' status and has no entries remaining.
    """
    try:
        RecordModel, EntryModel = get_models(warehouse)
        record = db.query(RecordModel).filter(RecordModel.id == record_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="Record not found")

        if record.status != "pending":
            raise HTTPException(status_code=400, detail="Only pending records can be cancelled")

        # Check that all entries have been removed
        entry_count = db.query(EntryModel).filter(EntryModel.record_id == record_id).count()
        if entry_count > 0:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot cancel: {entry_count} entries still exist. Delete all entries first.",
            )

        db.delete(record)
        db.commit()

        return {
            "success": True,
            "message": "Pending record cancelled and deleted successfully",
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error cancelling record: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to cancel record: {str(e)}")


@router.delete("/entry/{entry_id}")
def delete_single_entry(
    entry_id: int,
    warehouse: str = Query("W202"),
    db: Session = Depends(get_db),
):
    """
    Delete a single entry from a pending record.
    """
    try:
        RecordModel, EntryModel = get_models(warehouse)
        entry = db.query(EntryModel).filter(EntryModel.id == entry_id).first()
        if not entry:
            raise HTTPException(status_code=404, detail="Entry not found")

        record_id = entry.record_id
        record = db.query(RecordModel).filter(RecordModel.id == record_id).first()

        db.delete(entry)

        # Update entry count
        if record:
            record.entry_count = max(0, record.entry_count - 1)

        db.commit()

        return {
            "success": True,
            "record_id": record_id,
            "entry_count": record.entry_count if record else 0,
            "message": "Entry deleted successfully",
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting entry: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete entry: {str(e)}")


@router.get("/", response_model=MDRecordListResponse)
def get_metal_detector_records(
    warehouse: str = Query("W202"),
    db: Session = Depends(get_db),
):
    """
    Get all metal detector records (summary list).
    """
    RecordModel, _ = get_models(warehouse)
    records = db.query(RecordModel).order_by(desc(RecordModel.created_at)).all()
    return {"records": records, "total": len(records)}


@router.get("/{record_id}", response_model=MDRecordWithEntriesResponse)
def get_metal_detector_record(
    record_id: int,
    warehouse: str = Query("W202"),
    db: Session = Depends(get_db),
):
    """
    Get a specific metal detector record with all its entries.
    """
    RecordModel, _ = get_models(warehouse)
    record = db.query(RecordModel).filter(RecordModel.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    return record


@router.put("/{record_id}")
def update_metal_detector_record(
    record_id: int,
    payload: MDRecordUpdate,
    warehouse: str = Query("W202"),
    current_user: dict = Depends(require_authorized_user),
    db: Session = Depends(get_db),
):
    """
    Update a metal detector record and its entries.
    Only pooja.parkar@candorfoods.in is authorized.
    """
    RecordModel, EntryModel = get_models(warehouse)
    record = db.query(RecordModel).filter(RecordModel.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    # Update record-level fields
    update_data = payload.model_dump(exclude_unset=True, exclude={"entries"})
    for field, value in update_data.items():
        setattr(record, field, value)

    # Update entries if provided
    if payload.entries is not None:
        existing_entries = (
            db.query(EntryModel)
            .filter(EntryModel.record_id == record_id)
            .order_by(EntryModel.id)
            .all()
        )
        for i, entry_update in enumerate(payload.entries):
            if i < len(existing_entries):
                entry_data = entry_update.model_dump(exclude_unset=True)
                for field, value in entry_data.items():
                    setattr(existing_entries[i], field, value)

    db.commit()
    db.refresh(record)

    return {"success": True, "message": "Record updated successfully", "record_id": record.id}


@router.put("/entry/{entry_id}")
def update_single_entry(
    entry_id: int,
    payload: MDEntryUpdate,
    warehouse: str = Query("W202"),
    current_user: dict = Depends(require_authorized_user),
    db: Session = Depends(get_db),
):
    """
    Update a single metal detector entry by its ID.
    Only pooja.parkar@candorfoods.in is authorized.
    """
    _, EntryModel = get_models(warehouse)
    entry = db.query(EntryModel).filter(EntryModel.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(entry, field, value)

    db.commit()
    db.refresh(entry)

    return {"success": True, "message": "Entry updated successfully", "entry_id": entry.id}


@router.delete("/{record_id}")
def delete_metal_detector_record(
    record_id: int,
    warehouse: str = Query("W202"),
    current_user: dict = Depends(require_authorized_user),
    db: Session = Depends(get_db),
):
    """
    Delete a metal detector record and all its entries.
    Only pooja.parkar@candorfoods.in is authorized.
    """
    RecordModel, _ = get_models(warehouse)
    record = db.query(RecordModel).filter(RecordModel.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")

    db.delete(record)
    db.commit()

    return {"success": True, "message": "Record deleted successfully"}
