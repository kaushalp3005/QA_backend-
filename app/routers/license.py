from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from typing import Optional
from datetime import date, datetime
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.models.license import License
from app.schemas.license import (
    LicenseCreate,
    LicenseUpdate,
    LicenseResponse,
    LicenseListResponse,
)

router = APIRouter(prefix="/licenses", tags=["licenses"])


@router.get("", response_model=LicenseListResponse)
def get_licenses(
    company_name: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=10000),  # Increased limit to allow loading all records
    db: Session = Depends(get_db),
):
    """Get list of licenses with pagination and filters"""
    print(f"GET /licenses called with: company_name={company_name}, status={status}, page={page}, limit={limit}")

    query = db.query(License)
    print(f"Initial query created")

    if company_name:
        print(f"Filtering by company_name ILIKE %{company_name}%")
        query = query.filter(License.company_name.ilike(f"%{company_name}%"))

    if status:
        print(f"Filtering by status: {status}")
        query = query.filter(License.status == status)

    # Get total count
    total = query.count()
    print(f"Total records found: {total}")

    # Apply pagination
    offset = (page - 1) * limit
    licenses = query.order_by(License.created_at.desc()).offset(offset).limit(limit).all()
    print(f"Retrieved {len(licenses)} licenses for page {page}")

    # Log first license if exists
    if licenses:
        print(f"First license: {licenses[0].company_name} - {licenses[0].license_no}")
    else:
        print(f"No licenses found!")
        # Try without filters to see if data exists at all
        all_count = db.query(License).count()
        print(f"Total licenses in database (no filters): {all_count}")
    
    return LicenseListResponse(
        licenses=licenses,
        total=total,
        page=page,
        limit=limit,
    )


@router.get("/stats")
def get_license_stats(
    company_name: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Get license statistics"""
    print(f"GET /licenses/stats called with: company_name={company_name}")

    query = db.query(License)

    if company_name:
        print(f"Filtering stats by company_name ILIKE %{company_name}%")
        query = query.filter(License.company_name.ilike(f"%{company_name}%"))

    total = query.count()
    active = query.filter(License.status == "Active").count()
    expired = query.filter(License.status == "Expired").count()

    print(f"Stats: total={total}, active={active}, expired={expired}")
    
    # For expiring soon, we'll calculate it in Python since validity is a string
    expiring_soon = 0
    
    return {
        "total": total,
        "active": active,
        "expired": expired,
        "expiring_soon": expiring_soon,
    }


@router.get("/{license_id}", response_model=LicenseResponse)
def get_license(
    license_id: int,
    db: Session = Depends(get_db),
):
    """Get a specific license by ID"""
    license = db.query(License).filter(License.id == license_id).first()
    
    if not license:
        raise HTTPException(status_code=404, detail="License not found")
    
    return license


@router.post("", response_model=LicenseResponse, status_code=201)
def create_license(
    license_data: LicenseCreate,
    db: Session = Depends(get_db),
):
    """Create a new license"""
    license = License(**license_data.model_dump())
    
    db.add(license)
    db.commit()
    db.refresh(license)
    
    return license


@router.put("/{license_id}", response_model=LicenseResponse)
def update_license(
    license_id: int,
    license_data: LicenseUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing license"""
    print(f"PUT /licenses/{license_id} called")
    update_payload = license_data.model_dump(exclude_unset=True)
    print(f"Update data: {update_payload}")

    license = db.query(License).filter(License.id == license_id).first()

    if not license:
        print(f"License {license_id} not found")
        raise HTTPException(status_code=404, detail="License not found")
    
    # Validate/massage fields before applying
    try:
        # Handle status against DB CHECK constraint
        if "status" in update_payload:
            incoming_status = update_payload.get("status")
            # Map UI value to DB accepted value
            if incoming_status == "Surrendered":
                update_payload["status"] = "Surrender"
            
            # DB constraint likely allows only specific values (e.g., Active, Surrender)
            allowed_statuses = {"Active", "Surrender"}
            if update_payload["status"] not in allowed_statuses:
                # If it's a derived state like Expired/Expiring Soon, reject gracefully
                print(f"Invalid status '{incoming_status}' against DB CHECK. Allowed: {allowed_statuses}")
                raise HTTPException(
                    status_code=400,
                    detail={
                        "message": "Invalid status value",
                        "allowed": list(allowed_statuses),
                        "received": incoming_status,
                        "hint": "Status like 'Expired' is derived from validity and not stored. Remove status from payload or use allowed values.",
                    },
                )

        # Apply only provided, validated fields
        for field, value in update_payload.items():
            setattr(license, field, value)

        db.commit()
        db.refresh(license)
    except HTTPException:
        # Pass through cleanly
        db.rollback()
        raise
    except IntegrityError as ie:
        # Rollback and surface a readable error instead of 500
        db.rollback()
        print(f"IntegrityError while updating license {license_id}: {ie}")
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Database constraint violated while updating license",
                "error": str(ie.orig) if hasattr(ie, "orig") else str(ie),
            },
        )
    except Exception as e:
        db.rollback()
        print(f"Unexpected error while updating license {license_id}: {e}")
        raise HTTPException(status_code=500, detail="Unexpected error while updating license")

    print(f"License {license_id} updated successfully")
    return license


@router.delete("/{license_id}")
def delete_license(
    license_id: int,
    db: Session = Depends(get_db),
):
    """Delete a license"""
    license = db.query(License).filter(License.id == license_id).first()
    
    if not license:
        raise HTTPException(status_code=404, detail="License not found")
    
    db.delete(license)
    db.commit()
    
    return {"message": "License deleted successfully"}
