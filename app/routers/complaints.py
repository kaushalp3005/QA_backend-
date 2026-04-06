from fastapi import APIRouter, Depends, HTTPException, Query, Path, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import text
import os
import shutil
import logging
from datetime import datetime
from typing import Optional, List

from app.core.database import get_db
from app.schemas.complaints import (
    ComplaintCreate, ComplaintCreateResponse, ComplaintDetail,
    ComplaintUpdate, ComplaintListResponse, ComplaintListItem,
    ComplaintDeleteResponse, StatsResponse, VideoUploadResponse
)
from app.services.s3_service import s3_service
from app.services.email_service import email_service

router = APIRouter(prefix="", tags=["complaints"])


def table_prefix(company: str) -> str:
    company = (company or "").upper()
    if company == "CDPL":
        return "cdpl"
    if company == "CFPL":
        return "cfpl"
    raise HTTPException(status_code=400, detail="company must be CDPL or CFPL")


def to_upper(s: Optional[str]) -> Optional[str]:
    if s is None:
        return None
    return s.strip().upper()


@router.post("/complaints", response_model=ComplaintCreateResponse)
def create_complaint(payload: ComplaintCreate, db: Session = Depends(get_db)):
    try:
        prefix = table_prefix(payload.company)

        # Generate complaint_id via DB function with complaint category
        # complaintNature contains the category (Food Safety or Non Food Safety)
        # Map frontend values (food_safety/non_food_safety) to database expected values
        complaint_nature_raw = payload.complaintNature or "non_food_safety"
        
        # Normalize the complaint nature value
        complaint_nature_lower = complaint_nature_raw.lower().strip()
        if complaint_nature_lower in ['food_safety', 'food safety']:
            complaint_category = "Food Safety"
        elif complaint_nature_lower in ['non_food_safety', 'non food safety', 'non-food safety']:
            complaint_category = "Non Food Safety"
        else:
            # Default to Non Food Safety if unrecognized
            complaint_category = "Non Food Safety"
        
        func_sql = text(f"SELECT generate_{prefix}_complaint_id(:category) AS complaint_id")
        complaint_id = db.execute(func_sql, {"category": complaint_category}).scalar_one()

        # Insert master
        insert_sql = text(f"""
            INSERT INTO {prefix}_complaints (
              complaint_id, customer_id, customer_name, received_date, manufacturing_date,
              item_category, item_subcategory, item_description, batch_code,
              quantity_rejected, quantity_approved, uom, complaint_nature, other_complaint_nature,
              qa_assessment, justified_status, measures_to_resolve, remarks, created_by
            ) VALUES (
              :complaint_id,
              (SELECT id FROM {prefix}_customers WHERE customer_name = :customer_name LIMIT 1),
              :customer_name, :received_date, :manufacturing_date,
              :item_category, :item_subcategory, :item_description, :batch_code,
              :quantity_rejected, :quantity_approved, :uom, :complaint_nature, :other_complaint_nature,
              :qa_assessment, :justified_status, :measures_to_resolve, :remarks, :created_by
            ) RETURNING id, created_at, updated_at
        """)

        master = db.execute(
            insert_sql,
            {
                "complaint_id": complaint_id,
                "customer_name": payload.customerName,
                "received_date": payload.receivedDate,
                "manufacturing_date": payload.manufacturingDate,
                "item_category": payload.itemCategory,
                "item_subcategory": payload.itemSubcategory,
                "item_description": payload.itemDescription,
                "batch_code": payload.batchCode,
                "quantity_rejected": payload.quantityRejected,
                "quantity_approved": payload.quantityApproved,
                "uom": payload.uom,
                "complaint_nature": payload.complaintNature,
                "other_complaint_nature": payload.otherComplaintNature,
                "qa_assessment": payload.qaAssessment,
                "justified_status": payload.justifiedStatus,
                "measures_to_resolve": payload.measuresToResolve,
                "remarks": payload.remarks,
                "created_by": payload.createdBy,
            },
        ).mappings().one()
        complaint_pk = master["id"]

        # Insert articles
        article_rows = []
        if payload.articles:
            art_sql = text(
                f"""
                INSERT INTO {prefix}_complaint_articles (
                  complaint_id, item_category, item_subcategory, item_description, quantity, uom
                ) VALUES (
                  :complaint_id, :item_category, :item_subcategory, :item_description, :quantity, :uom
                ) RETURNING id
                """
            )
            for a in payload.articles:
                row = db.execute(
                    art_sql,
                    {
                        "complaint_id": complaint_pk,
                        "item_category": a.itemCategory,
                        "item_subcategory": a.itemSubcategory,
                        "item_description": a.itemDescription,
                        "quantity": a.quantity,
                        "uom": a.uom,
                    },
                ).scalar_one()
                article_rows.append({
                    "id": row,
                    "itemCategory": to_upper(a.itemCategory),
                    "itemSubcategory": to_upper(a.itemSubcategory) if a.itemSubcategory else None,
                    "itemDescription": to_upper(a.itemDescription),
                    "quantity": a.quantity,
                    "uom": to_upper(a.uom) if a.uom else None,
                })

        # Insert proof images as proofs entries (paths only)
        if payload.proofImages:
            proof_sql = text(
                f"""
                INSERT INTO {prefix}_complaint_proofs (
                  complaint_id, file_name, file_type, file_size, s3_bucket, s3_key, s3_url, uploaded_by
                ) VALUES (
                  :complaint_id, :file_name, :file_type, NULL, NULL, :s3_key, :s3_url, :uploaded_by
                )
                """
            )
            for img_path in payload.proofImages:
                file_name = os.path.basename(img_path)
                db.execute(
                    proof_sql,
                    {
                        "complaint_id": complaint_pk,
                        "file_name": file_name,
                        "file_type": "image/*",
                        "s3_key": img_path,
                        "s3_url": img_path,
                        "uploaded_by": payload.createdBy,
                    },
                )

        db.commit()

        # Send email notification to yash@candorfoods.in
        try:
            email_service.send_complaint_created_notification(
                complaint_id=complaint_id,
                complaint_type=payload.complaintNature or "N/A",
                customer_name=payload.customerName,
                company_code=payload.company,
                created_by=payload.createdBy
            )
        except Exception as email_error:
            # Log but don't fail the complaint creation
            logging.error(f"Failed to send complaint notification email: {str(email_error)}")

        # Build response
        data = ComplaintDetail(
            id=complaint_pk,
            complaintId=complaint_id,
            company=payload.company,
            customerName=to_upper(payload.customerName),
            receivedDate=payload.receivedDate,
            manufacturingDate=payload.manufacturingDate,
            itemCategory=to_upper(payload.itemCategory) if payload.itemCategory else None,
            itemSubcategory=to_upper(payload.itemSubcategory) if payload.itemSubcategory else None,
            itemDescription=to_upper(payload.itemDescription) if payload.itemDescription else None,
            batchCode=to_upper(payload.batchCode) if payload.batchCode else None,
            quantityRejected=payload.quantityRejected,
            quantityApproved=payload.quantityApproved,
            uom=to_upper(payload.uom) if payload.uom else None,
            complaintNature=to_upper(payload.complaintNature) if payload.complaintNature else None,
            otherComplaintNature=to_upper(payload.otherComplaintNature) if payload.otherComplaintNature else None,
            qaAssessment=to_upper(payload.qaAssessment) if payload.qaAssessment else None,
            justifiedStatus=to_upper(payload.justifiedStatus) if payload.justifiedStatus else None,
            remarks=to_upper(payload.remarks) if payload.remarks else None,
            proofImages=payload.proofImages,
            articles=article_rows,
            createdBy=to_upper(payload.createdBy),
            updatedBy=None,
            createdAt=master["created_at"].isoformat() if master.get("created_at") else None,
            updatedAt=master["updated_at"].isoformat() if master.get("updated_at") else None,
            sampleVideo=None,
        )

        return ComplaintCreateResponse(success=True, data=data, message="Complaint created successfully")

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create complaint: {str(e)}")


@router.get("/complaints", response_model=ComplaintListResponse)
def list_complaints(
    company: str = Query(..., pattern="^(CFPL|CDPL)$"),
    status: Optional[str] = None,
    customerName: Optional[str] = None,
    fromDate: Optional[str] = None,
    toDate: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    try:
        prefix = table_prefix(company)

        where = ["1=1"]
        params = {}
        if customerName:
            where.append("customer_name ILIKE :cust")
            params["cust"] = f"%{customerName}%"
        if fromDate:
            where.append("received_date >= :from")
            params["from"] = fromDate
        if toDate:
            where.append("received_date <= :to")
            params["to"] = toDate
        where_sql = " AND ".join(where)

        list_sql = text(f"""
            WITH base AS (
                SELECT c.id,
                       c.complaint_id,
                       c.customer_name,
                       c.item_description,
                       c.batch_code,
                       c.qa_assessment,
                       c.justified_status,
                       c.quantity_rejected,
                       c.measures_to_resolve,
                       c.received_date,
                       c.created_at,
                       c.updated_at,
                       (SELECT p.s3_url FROM {prefix}_complaint_proofs p
                          WHERE p.complaint_id = c.id
                            AND (p.file_type ILIKE 'video/%' OR p.file_name ~* '\\.(mp4|mov|avi|mkv)$')
                          ORDER BY p.uploaded_at DESC
                          LIMIT 1) AS sample_video
                FROM {prefix}_complaints c
                WHERE {where_sql}
            )
            SELECT * FROM base
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """)
        count_sql = text(f"""
            SELECT COUNT(*) FROM {prefix}_complaints c WHERE {where_sql}
        """)

        rows = db.execute(list_sql, {**params, "limit": limit, "offset": (page - 1) * limit}).mappings().all()
        total = db.execute(count_sql, params).scalar_one()

        items: List[ComplaintListItem] = []
        for r in rows:
            items.append(
                ComplaintListItem(
                    id=r["id"],
                    complaintId=r["complaint_id"],
                    company=company,
                    customerName=to_upper(r["customer_name"]) if r["customer_name"] else "",
                    itemDescription=to_upper(r["item_description"]) if r["item_description"] else None,
                    batchCode=to_upper(r["batch_code"]) if r["batch_code"] else None,
                    status=to_upper(status) if status else "OPEN",
                    qaAssessment=to_upper(r["qa_assessment"]) if r["qa_assessment"] else None,
                    justifiedStatus=to_upper(r["justified_status"]) if r["justified_status"] else None,
                    quantityRejected=r["quantity_rejected"],
                    estimatedLoss=None,
                    measuresToResolve=r["measures_to_resolve"] if r.get("measures_to_resolve") else None,
                    receivedDate=r["received_date"].isoformat() if hasattr(r["received_date"], 'isoformat') else str(r["received_date"]),
                    createdAt=r["created_at"].isoformat() if r.get("created_at") else None,
                    updatedAt=r["updated_at"].isoformat() if r.get("updated_at") else None,
                    sampleVideo=r["sample_video"],
                )
            )

        return ComplaintListResponse(
            success=True,
            data=items,
            meta={
                "total": total,
                "page": page,
                "limit": limit,
                "totalPages": (total + limit - 1) // limit,
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch complaints: {str(e)}")


@router.get("/complaints/by-complaint-id/{complaint_id}", response_model=ComplaintDetail)
def get_complaint_by_complaint_id(complaint_id: str, company: str = Query(..., pattern="^(CFPL|CDPL)$"), db: Session = Depends(get_db)):
    """
    Get complaint by complaint_id (string format like CCNFS-2025-11-002)
    """
    try:
        prefix = table_prefix(company)

        master = db.execute(
            text(f"SELECT * FROM {prefix}_complaints WHERE complaint_id = :complaint_id"), 
            {"complaint_id": complaint_id}
        ).mappings().first()
        
        if not master:
            raise HTTPException(status_code=404, detail="Complaint not found")

        # Get numeric ID for fetching related data
        complaint_numeric_id = master["id"]

        arts = db.execute(
            text(f"SELECT id, item_category, item_subcategory, item_description, quantity, uom FROM {prefix}_complaint_articles WHERE complaint_id = :id ORDER BY id"),
            {"id": complaint_numeric_id},
        ).mappings().all()

        imgs = db.execute(
            text(
                f"""
                SELECT s3_url AS path FROM {prefix}_complaint_proofs
                WHERE complaint_id = :id AND (file_type ILIKE 'image/%' OR file_name ~* '\\.(png|jpg|jpeg|webp)$')
                ORDER BY uploaded_at
                """
            ),
            {"id": complaint_numeric_id},
        ).scalars().all()

        video = db.execute(
            text(
                f"""
                SELECT s3_url FROM {prefix}_complaint_proofs
                WHERE complaint_id = :id AND (file_type ILIKE 'video/%' OR file_name ~* '\\.(mp4|mov|avi|mkv)$')
                ORDER BY uploaded_at DESC LIMIT 1
                """
            ),
            {"id": complaint_numeric_id},
        ).scalar()

        d = ComplaintDetail(
            id=master["id"],
            complaintId=master["complaint_id"],
            company=company,
            customerName=to_upper(master["customer_name"]) if master["customer_name"] else "",
            receivedDate=master["received_date"].isoformat() if hasattr(master["received_date"], 'isoformat') else str(master["received_date"]),
            manufacturingDate=master["manufacturing_date"].isoformat() if master.get("manufacturing_date") and hasattr(master["manufacturing_date"], 'isoformat') else (str(master["manufacturing_date"]) if master.get("manufacturing_date") else None),
            itemCategory=to_upper(master.get("item_category")) if master.get("item_category") else None,
            itemSubcategory=to_upper(master.get("item_subcategory")) if master.get("item_subcategory") else None,
            itemDescription=to_upper(master.get("item_description")) if master.get("item_description") else None,
            batchCode=to_upper(master.get("batch_code")) if master.get("batch_code") else None,
            quantityRejected=master.get("quantity_rejected"),
            quantityApproved=master.get("quantity_approved"),
            uom=to_upper(master.get("uom")) if master.get("uom") else None,
            complaintNature=to_upper(master.get("complaint_nature")) if master.get("complaint_nature") else None,
            otherComplaintNature=to_upper(master.get("other_complaint_nature")) if master.get("other_complaint_nature") else None,
            qaAssessment=to_upper(master.get("qa_assessment")) if master.get("qa_assessment") else None,
            justifiedStatus=to_upper(master.get("justified_status")) if master.get("justified_status") else None,
            measuresToResolve=master.get("measures_to_resolve"),
            remarks=to_upper(master.get("remarks")) if master.get("remarks") else None,
            proofImages=imgs,
            articles=[
                {
                    "id": a["id"],
                    "itemCategory": to_upper(a["item_category"]) if a["item_category"] else None,
                    "itemSubcategory": to_upper(a["item_subcategory"]) if a["item_subcategory"] else None,
                    "itemDescription": to_upper(a["item_description"]) if a["item_description"] else None,
                    "quantity": a["quantity"],
                    "uom": to_upper(a["uom"]) if a["uom"] else None,
                }
                for a in arts
            ],
            createdBy=to_upper(master.get("created_by")) if master.get("created_by") else None,
            updatedBy=None,
            createdAt=master.get("created_at").isoformat() if master.get("created_at") else None,
            updatedAt=master.get("updated_at").isoformat() if master.get("updated_at") else None,
            sampleVideo=video,
        )
        return d
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch complaint: {str(e)}")


@router.get("/complaints/{id}", response_model=ComplaintDetail)
def get_complaint(id: int = Path(..., ge=1), company: str = Query(..., pattern="^(CFPL|CDPL)$"), db: Session = Depends(get_db)):
    try:
        prefix = table_prefix(company)

        master = db.execute(text(f"SELECT * FROM {prefix}_complaints WHERE id = :id"), {"id": id}).mappings().first()
        if not master:
            raise HTTPException(status_code=404, detail="Complaint not found")

        arts = db.execute(
            text(f"SELECT id, item_category, item_subcategory, item_description, quantity, uom FROM {prefix}_complaint_articles WHERE complaint_id = :id ORDER BY id"),
            {"id": id},
        ).mappings().all()

        imgs = db.execute(
            text(
                f"""
                SELECT s3_url AS path FROM {prefix}_complaint_proofs
                WHERE complaint_id = :id AND (file_type ILIKE 'image/%' OR file_name ~* '\\.(png|jpg|jpeg|webp)$')
                ORDER BY uploaded_at
                """
            ),
            {"id": id},
        ).scalars().all()

        video = db.execute(
            text(
                f"""
                SELECT s3_url FROM {prefix}_complaint_proofs
                WHERE complaint_id = :id AND (file_type ILIKE 'video/%' OR file_name ~* '\\.(mp4|mov|avi|mkv)$')
                ORDER BY uploaded_at DESC LIMIT 1
                """
            ),
            {"id": id},
        ).scalar()

        d = ComplaintDetail(
            id=master["id"],
            complaintId=master["complaint_id"],
            company=company,
            customerName=to_upper(master["customer_name"]) if master["customer_name"] else "",
            receivedDate=master["received_date"].isoformat() if hasattr(master["received_date"], 'isoformat') else str(master["received_date"]),
            manufacturingDate=master["manufacturing_date"].isoformat() if master.get("manufacturing_date") and hasattr(master["manufacturing_date"], 'isoformat') else (str(master["manufacturing_date"]) if master.get("manufacturing_date") else None),
            itemCategory=to_upper(master.get("item_category")) if master.get("item_category") else None,
            itemSubcategory=to_upper(master.get("item_subcategory")) if master.get("item_subcategory") else None,
            itemDescription=to_upper(master.get("item_description")) if master.get("item_description") else None,
            batchCode=to_upper(master.get("batch_code")) if master.get("batch_code") else None,
            quantityRejected=master.get("quantity_rejected"),
            quantityApproved=master.get("quantity_approved"),
            uom=to_upper(master.get("uom")) if master.get("uom") else None,
            complaintNature=to_upper(master.get("complaint_nature")) if master.get("complaint_nature") else None,
            otherComplaintNature=to_upper(master.get("other_complaint_nature")) if master.get("other_complaint_nature") else None,
            qaAssessment=to_upper(master.get("qa_assessment")) if master.get("qa_assessment") else None,
            justifiedStatus=to_upper(master.get("justified_status")) if master.get("justified_status") else None,
            measuresToResolve=master.get("measures_to_resolve"),
            remarks=to_upper(master.get("remarks")) if master.get("remarks") else None,
            proofImages=imgs,
            articles=[
                {
                    "id": a["id"],
                    "itemCategory": to_upper(a["item_category"]) if a["item_category"] else None,
                    "itemSubcategory": to_upper(a["item_subcategory"]) if a["item_subcategory"] else None,
                    "itemDescription": to_upper(a["item_description"]) if a["item_description"] else None,
                    "quantity": a["quantity"],
                    "uom": to_upper(a["uom"]) if a["uom"] else None,
                }
                for a in arts
            ],
            createdBy=to_upper(master.get("created_by")) if master.get("created_by") else None,
            updatedBy=None,
            createdAt=master.get("created_at").isoformat() if master.get("created_at") else None,
            updatedAt=master.get("updated_at").isoformat() if master.get("updated_at") else None,
            sampleVideo=video,
        )
        return d
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch complaint: {str(e)}")


@router.put("/complaints/{id}")
def update_complaint(id: int, payload: ComplaintUpdate, db: Session = Depends(get_db)):
    try:
        prefix = table_prefix(payload.company)

        # Fetch current complaint to check if category has changed
        current_complaint = db.execute(
            text(f"SELECT complaint_id, complaint_nature FROM {prefix}_complaints WHERE id = :id"),
            {"id": id}
        ).mappings().first()
        
        if not current_complaint:
            raise HTTPException(status_code=404, detail="Complaint not found")
        
        current_complaint_id = current_complaint["complaint_id"]
        current_complaint_nature = current_complaint["complaint_nature"]
        
        # Normalize the new complaint nature to determine category
        new_complaint_nature_raw = payload.complaintNature or "non_food_safety"
        new_complaint_nature_lower = (new_complaint_nature_raw or "").lower().strip().replace("-", " ").replace("_", " ")
        
        logging.info(f"🔍 UPDATE COMPLAINT {id} - START")
        logging.info(f"  Current complaint_id: '{current_complaint_id}'")
        logging.info(f"  Current complaint_nature (raw from DB): '{current_complaint_nature}'")
        logging.info(f"  New complaint_nature (raw from payload): '{new_complaint_nature_raw}'")
        logging.info(f"  New complaint_nature (normalized): '{new_complaint_nature_lower}'")
        logging.info(f"  Payload complaintNature type: {type(payload.complaintNature)}")
        logging.info(f"  Payload complaintNature value: '{payload.complaintNature}'")
        
        # Determine new category - check for food safety keywords
        if 'food' in new_complaint_nature_lower and 'safety' in new_complaint_nature_lower:
            new_category = "Food Safety"
        elif 'non' in new_complaint_nature_lower or 'non-food' in new_complaint_nature_lower:
            new_category = "Non Food Safety"
        else:
            # Default based on exact match
            if new_complaint_nature_lower in ['food_safety', 'food safety', 'foodsafety']:
                new_category = "Food Safety"
            else:
                new_category = "Non Food Safety"
        
        # Normalize current complaint nature to determine category
        current_complaint_nature_lower = (current_complaint_nature or "").lower().strip().replace("-", " ").replace("_", " ")
        logging.info(f"  Current complaint_nature (normalized): '{current_complaint_nature_lower}'")
        
        # Determine current category - check for food safety keywords
        if 'food' in current_complaint_nature_lower and 'safety' in current_complaint_nature_lower:
            current_category = "Food Safety"
        elif 'non' in current_complaint_nature_lower or 'non-food' in current_complaint_nature_lower:
            current_category = "Non Food Safety"
        else:
            # Default based on exact match
            if current_complaint_nature_lower in ['food_safety', 'food safety', 'foodsafety']:
                current_category = "Food Safety"
            else:
                current_category = "Non Food Safety"
        
        logging.info(f"  Current category (normalized): '{current_category}'")
        logging.info(f"  New category (normalized): '{new_category}'")
        
        # Check if category has changed
        category_changed = new_category != current_category
        new_complaint_id = current_complaint_id
        
        logging.info(f"  Category changed: {category_changed}")
        logging.info(f"  Current complaint_id: '{current_complaint_id}'")
        
        if category_changed:
            logging.info(f"  ⚠️ CATEGORY CHANGE DETECTED!")
            logging.info(f"    Old: '{current_category}' -> New: '{new_category}'")
        
        # If category changed, generate new complaint ID
        if category_changed:
            logging.info(f"  🔄 Generating new complaint ID...")
            logging.info(f"    Prefix: {prefix}")
            logging.info(f"    Category: '{new_category}'")
            func_sql = text(f"SELECT generate_{prefix}_complaint_id(:category) AS complaint_id")
            new_complaint_id = db.execute(func_sql, {"category": new_category}).scalar_one()
            logging.info(f"  ✅ Generated new complaint_id: '{new_complaint_id}'")
            logging.info(f"    Old ID: '{current_complaint_id}'")
            logging.info(f"    New ID: '{new_complaint_id}'")
        else:
            logging.info(f"  ℹ️ No category change - keeping existing complaint_id: '{current_complaint_id}'")

        # Build update query - include complaint_id if it changed
        if category_changed:
            upd = text(f"""
                UPDATE {prefix}_complaints
                   SET complaint_id = :new_complaint_id,
                       customer_name = :customer_name,
                       received_date = :received_date,
                       manufacturing_date = :manufacturing_date,
                       item_category = :item_category,
                       item_subcategory = :item_subcategory,
                       item_description = :item_description,
                       batch_code = :batch_code,
                       quantity_rejected = :quantity_rejected,
                       quantity_approved = :quantity_approved,
                       uom = :uom,
                       complaint_nature = :complaint_nature,
                       other_complaint_nature = :other_complaint_nature,
                       qa_assessment = :qa_assessment,
                       justified_status = :justified_status,
                       measures_to_resolve = :measures_to_resolve,
                       remarks = :remarks,
                       updated_at = NOW()
                 WHERE id = :id
            """)
            update_params = {
                "id": id,
                "new_complaint_id": new_complaint_id,
                "customer_name": payload.customerName,
                "received_date": payload.receivedDate,
                "manufacturing_date": payload.manufacturingDate,
                "item_category": payload.itemCategory,
                "item_subcategory": payload.itemSubcategory,
                "item_description": payload.itemDescription,
                "batch_code": payload.batchCode,
                "quantity_rejected": payload.quantityRejected,
                "quantity_approved": payload.quantityApproved,
                "uom": payload.uom,
                "complaint_nature": payload.complaintNature,
                "other_complaint_nature": payload.otherComplaintNature,
                "qa_assessment": payload.qaAssessment,
                "justified_status": payload.justifiedStatus,
                "measures_to_resolve": payload.measuresToResolve,
                "remarks": payload.remarks,
            }
        else:
            upd = text(f"""
                UPDATE {prefix}_complaints
                   SET customer_name = :customer_name,
                       received_date = :received_date,
                       manufacturing_date = :manufacturing_date,
                       item_category = :item_category,
                       item_subcategory = :item_subcategory,
                       item_description = :item_description,
                       batch_code = :batch_code,
                       quantity_rejected = :quantity_rejected,
                       quantity_approved = :quantity_approved,
                       uom = :uom,
                       complaint_nature = :complaint_nature,
                       other_complaint_nature = :other_complaint_nature,
                       qa_assessment = :qa_assessment,
                       justified_status = :justified_status,
                       measures_to_resolve = :measures_to_resolve,
                       remarks = :remarks,
                       updated_at = NOW()
                 WHERE id = :id
            """)
            update_params = {
                "id": id,
                "customer_name": payload.customerName,
                "received_date": payload.receivedDate,
                "manufacturing_date": payload.manufacturingDate,
                "item_category": payload.itemCategory,
                "item_subcategory": payload.itemSubcategory,
                "item_description": payload.itemDescription,
                "batch_code": payload.batchCode,
                "quantity_rejected": payload.quantityRejected,
                "quantity_approved": payload.quantityApproved,
                "uom": payload.uom,
                "complaint_nature": payload.complaintNature,
                "other_complaint_nature": payload.otherComplaintNature,
                "qa_assessment": payload.qaAssessment,
                "justified_status": payload.justifiedStatus,
                "measures_to_resolve": payload.measuresToResolve,
                "remarks": payload.remarks,
            }
        
        logging.info(f"  📝 Executing UPDATE query...")
        if category_changed:
            logging.info(f"    Will update complaint_id: '{current_complaint_id}' -> '{new_complaint_id}'")
        
        res = db.execute(upd, update_params)
        if res.rowcount == 0:
            db.rollback()
            logging.error(f"  ❌ UPDATE FAILED: No rows affected")
            raise HTTPException(status_code=404, detail="Complaint not found")
        
        logging.info(f"  ✅ UPDATE successful: {res.rowcount} row(s) affected")

        # If complaint_id changed, update references in RCA and Fishbone tables
        if category_changed:
            logging.info(f"  🔗 Updating related records (RCA, Fishbone)...")
            # Update RCA records
            rca_result = db.execute(
                text(f"UPDATE {prefix}_rca SET complaint_id = :new_complaint_id WHERE complaint_id = :old_complaint_id"),
                {"new_complaint_id": new_complaint_id, "old_complaint_id": current_complaint_id}
            )
            logging.info(f"    RCA records updated: {rca_result.rowcount} row(s)")
            # Update Fishbone records
            fishbone_result = db.execute(
                text(f"UPDATE {prefix}_fishbone SET complaint_id = :new_complaint_id WHERE complaint_id = :old_complaint_id"),
                {"new_complaint_id": new_complaint_id, "old_complaint_id": current_complaint_id}
            )
            logging.info(f"    Fishbone records updated: {fishbone_result.rowcount} row(s)")
            logging.info(f"  ✅ Related records updated to reference new complaint_id: {new_complaint_id}")

        # Replace articles
        db.execute(text(f"DELETE FROM {prefix}_complaint_articles WHERE complaint_id = :id"), {"id": id})
        if payload.articles:
            art_sql = text(
                f"""
                INSERT INTO {prefix}_complaint_articles (
                  complaint_id, item_category, item_subcategory, item_description, quantity, uom
                ) VALUES (
                  :complaint_id, :item_category, :item_subcategory, :item_description, :quantity, :uom
                )
                """
            )
            for a in payload.articles:
                db.execute(
                    art_sql,
                    {
                        "complaint_id": id,
                        "item_category": a.itemCategory,
                        "item_subcategory": a.itemSubcategory,
                        "item_description": a.itemDescription,
                        "quantity": a.quantity,
                        "uom": a.uom,
                    },
                )

        # Insert only NEW proof images (skip duplicates already in DB)
        if payload.proofImages:
            existing_urls = db.execute(
                text(f"SELECT s3_url FROM {prefix}_complaint_proofs WHERE complaint_id = :id"),
                {"id": id},
            ).scalars().all()
            existing_url_set = set(existing_urls)

            proof_sql = text(
                f"""
                INSERT INTO {prefix}_complaint_proofs (
                  complaint_id, file_name, file_type, file_size, s3_bucket, s3_key, s3_url, uploaded_by
                ) VALUES (
                  :complaint_id, :file_name, :file_type, NULL, NULL, :s3_key, :s3_url, :uploaded_by
                )
                """
            )
            for img_path in payload.proofImages:
                if img_path in existing_url_set:
                    continue
                file_name = os.path.basename(img_path)
                db.execute(
                    proof_sql,
                    {
                        "complaint_id": id,
                        "file_name": file_name,
                        "file_type": "image/*",
                        "s3_key": img_path,
                        "s3_url": img_path,
                        "uploaded_by": payload.updatedBy,
                    },
                )

        db.commit()
        logging.info(f"  💾 Transaction committed successfully")
        
        # Return refreshed detail
        refreshed_complaint = get_complaint(id=id, company=payload.company, db=db)
        logging.info(f"  📋 Refreshed complaint_id: '{refreshed_complaint.complaintId}'")
        logging.info(f"  📋 Refreshed complaint_nature: '{refreshed_complaint.complaintNature}'")
        logging.info(f"🔍 UPDATE COMPLAINT {id} - END")
        
        return refreshed_complaint

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update complaint: {str(e)}")


@router.delete("/complaints/{id}", response_model=ComplaintDeleteResponse)
def delete_complaint(id: int, company: str = Query(..., pattern="^(CFPL|CDPL)$"), db: Session = Depends(get_db)):
    try:
        prefix = table_prefix(company)
        # If you add RCA/CAPA checks, do here
        # Delete master cascades to articles/proofs/history
        res = db.execute(text(f"DELETE FROM {prefix}_complaints WHERE id = :id RETURNING complaint_id"), {"id": id}).scalar()
        if not res:
            db.rollback()
            raise HTTPException(status_code=404, detail="Complaint not found")
        db.commit()
        return ComplaintDeleteResponse(success=True, message="Complaint deleted successfully", data={"id": id, "complaintId": res})
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete complaint: {str(e)}")


@router.post("/sample-video", response_model=VideoUploadResponse)
async def upload_sample_video(
    file: UploadFile = File(...),
    complaintId: str = Form(...),
    company: str = Form(...),
    db: Session = Depends(get_db)
):
    """
    Upload sample video to S3 bucket
    Saves video reference in complaint_proofs table
    """
    try:
        prefix = table_prefix(company)
        
        # Validate file type
        allowed_types = ['video/mp4', 'video/mpeg', 'video/quicktime', 'video/x-msvideo', 'video/webm']
        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid video type. Allowed: MP4, MPEG, MOV, AVI, WebM"
            )
        
        # Validate file size (max 100MB for videos)
        max_size = 100 * 1024 * 1024  # 100MB
        file_size = 0
        chunk_size = 1024 * 1024  # 1MB chunks
        
        # Read file content
        file_content = await file.read()
        file_size = len(file_content)
        
        if file_size > max_size:
            raise HTTPException(
                status_code=400,
                detail=f"Video too large. Maximum size is 100MB"
            )
        
        # Reset file pointer
        await file.seek(0)
        
        # Upload to S3
        folder = f"sample-videos/{company.lower()}"
        video_url = s3_service.upload_file(
            file_obj=file.file,
            file_name=file.filename,
            folder=folder,
            content_type=file.content_type or 'video/mp4'
        )
        
        if not video_url:
            raise HTTPException(status_code=500, detail="Failed to upload video to S3")
        
        # Get complaint ID from database
        complaint_pk = (
            db.execute(text(f"SELECT id FROM {prefix}_complaints WHERE complaint_id = :cid"), {"cid": complaintId}).scalar()
        )
        if not complaint_pk:
            raise HTTPException(status_code=404, detail="Complaint not found")

        # Save video reference in proofs table
        proof_sql = text(
            f"""
            INSERT INTO {prefix}_complaint_proofs (
              complaint_id, file_name, file_type, file_size, s3_bucket, s3_key, s3_url, uploaded_by
            ) VALUES (
              :complaint_id, :file_name, :file_type, :file_size, NULL, :s3_key, :s3_url, :uploaded_by
            )
            RETURNING id
            """
        )
        result = db.execute(
            proof_sql,
            {
                "complaint_id": complaint_pk,
                "file_name": file.filename,
                "file_type": file.content_type or "video/mp4",
                "file_size": file_size,
                "s3_key": video_url,
                "s3_url": video_url,
                "uploaded_by": "SYSTEM",
            },
        )
        db.commit()

        return VideoUploadResponse(
            success=True,
            data={
                "path": video_url,
                "fileName": file.filename,
                "size": file_size,
                "type": file.content_type or "video/mp4",
                "complaintId": complaintId,
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to upload video: {str(e)}")


@router.delete("/sample-video")
async def delete_sample_video(
    complaintId: str = Query(...),
    company: str = Query(..., pattern="^(CFPL|CDPL)$"),
    db: Session = Depends(get_db)
):
    """
    Delete sample video from S3 and database
    """
    try:
        prefix = table_prefix(company)
        
        # Get complaint ID from database
        complaint_pk = (
            db.execute(text(f"SELECT id FROM {prefix}_complaints WHERE complaint_id = :cid"), {"cid": complaintId}).scalar()
        )
        if not complaint_pk:
            raise HTTPException(status_code=404, detail="Complaint not found")
        
        # Get video proof details
        proof_sql = text(f"""
            SELECT id, s3_key, s3_url FROM {prefix}_complaint_proofs 
            WHERE complaint_id = :complaint_id 
            AND (file_type ILIKE 'video/%' OR file_name ~* '\\.(mp4|mov|avi|mkv)$')
            ORDER BY uploaded_at DESC
            LIMIT 1
        """)
        proof = db.execute(proof_sql, {"complaint_id": complaint_pk}).mappings().first()
        
        if not proof:
            raise HTTPException(status_code=404, detail="Video not found")
        
        # Delete from S3 (optional - S3 service may not have delete method implemented)
        # Uncomment if s3_service has delete_file method
        # try:
        #     s3_service.delete_file(proof["s3_key"])
        # except Exception as e:
        #     print(f"Warning: Failed to delete from S3: {str(e)}")
        
        # Delete from database
        delete_sql = text(f"DELETE FROM {prefix}_complaint_proofs WHERE id = :proof_id")
        db.execute(delete_sql, {"proof_id": proof["id"]})
        db.commit()
        
        return {
            "success": True,
            "message": "Video deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete video: {str(e)}")


@router.post("/upload-complaint-images")
async def upload_complaint_images(
    files: List[UploadFile] = File(...),
    company: str = Query(..., pattern="^(CFPL|CDPL)$"),
):
    """
    Upload complaint images to S3 bucket
    Returns list of S3 URLs
    """
    try:
        logging.info(f"📤 Upload request received: {len(files)} files, company={company}")
        
        if not files:
            logging.error("❌ No files provided in request")
            raise HTTPException(status_code=400, detail="No files provided")
        
        # Log file details
        for idx, file in enumerate(files, 1):
            logging.info(f"File {idx}: {file.filename}, content_type={file.content_type}, size={file.size if hasattr(file, 'size') else 'unknown'}")
        
        # Validate file types
        allowed_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
        for file in files:
            ext = os.path.splitext(file.filename)[1].lower()
            if ext not in allowed_extensions:
                logging.error(f"❌ Invalid file type: {file.filename} ({ext})")
                raise HTTPException(
                    status_code=400, 
                    detail=f"Invalid file type: {file.filename}. Allowed: {', '.join(allowed_extensions)}"
                )
        
        logging.info(f"✅ File validation passed")
        
        # Upload files to S3
        folder = f"complaints/{company.lower()}"
        logging.info(f"📁 Uploading to S3 folder: {folder}")
        
        urls = s3_service.upload_multiple_files(files, folder=folder)

        if not urls:
            last_err = getattr(s3_service, 'last_error', None)
            logging.error(f"S3 upload returned empty URLs list. Last error: {last_err}")
            raise HTTPException(status_code=500, detail=f"Failed to upload images to S3: {last_err or 'unknown error'}")
        
        logging.info(f"✅ Upload complete: {len(urls)} files uploaded successfully")
        
        return {
            "success": True,
            "message": f"Uploaded {len(urls)} image(s) successfully",
            "urls": urls
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"❌ Upload error: {str(e)}")
        import traceback
        logging.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Failed to upload images: {str(e)}")


@router.delete("/delete-s3-image")
async def delete_s3_image(
    url: str = Query(..., description="S3 URL to delete"),
    db: Session = Depends(get_db),
):
    """
    Delete an image by URL from both PostgreSQL and S3 (simple exact match).
    - Removes rows where s3_url or s3_key equals the provided URL
    - Applies to both CFPL and CDPL proofs tables
    """
    try:
        # 1) Delete DB rows with exact URL match (no fallback patterns)
        deleted_total = 0
        for pref in ("cfpl", "cdpl"):
            del_sql = text(
                f"""
                DELETE FROM {pref}_complaint_proofs
                WHERE s3_url = :u OR s3_key = :u
                """
            )
            res = db.execute(del_sql, {"u": url})
            deleted_total += res.rowcount or 0

        db.commit()

        # 2) Delete from S3
        success = s3_service.delete_file(url)
        if not success:
            last_err = getattr(s3_service, 'last_error', None)
            raise HTTPException(status_code=500, detail=f"Failed to delete image from S3: {last_err or 'unknown error'}")

        return {
            "success": True,
            "message": "Image deleted from DB and S3",
            "deletedFromDb": deleted_total,
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete image: {str(e)}")


@router.get("/complaints/stats", response_model=StatsResponse)
def complaint_stats(company: str = Query(..., pattern="^(CFPL|CDPL)$"), month: str = Query(..., description="YYYY-MM"), db: Session = Depends(get_db)):
    try:
        prefix = table_prefix(company)

        total = db.execute(
            text(f"SELECT COUNT(*) FROM {prefix}_complaints WHERE TO_CHAR(received_date, 'YYYY-MM') = :m"),
            {"m": month},
        ).scalar()

        by_just = db.execute(
            text(
                f"SELECT LOWER(COALESCE(justified_status,'unknown')) AS key, COUNT(*) AS count FROM {prefix}_complaints WHERE TO_CHAR(received_date, 'YYYY-MM') = :m GROUP BY LOWER(COALESCE(justified_status,'unknown'))"
            ),
            {"m": month},
        ).mappings().all()

        top_customers = db.execute(
            text(
                f"SELECT UPPER(customer_name) AS name, COUNT(*) AS count FROM {prefix}_complaints WHERE TO_CHAR(received_date, 'YYYY-MM') = :m GROUP BY UPPER(customer_name) ORDER BY count DESC LIMIT 5"
            ),
            {"m": month},
        ).mappings().all()

        return StatsResponse(
            success=True,
            data={
                "total": total,
                "byStatus": {"open": None, "in_progress": None, "resolved": None, "closed": None},
                "byJustification": {row["key"]: row["count"] for row in by_just},
                "totalLoss": None,
                "avgResponseTime": None,
                "topCustomers": top_customers,
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")
