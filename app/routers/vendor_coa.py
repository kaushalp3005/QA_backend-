from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc
from typing import Optional
import os
from datetime import datetime
import uuid
import logging

from app.core.database import get_db
from app.core.config import settings
from app.models.vendor_coa import VendorCOA
from app.schemas.vendor_coa import VendorCOAResponse, VendorCOAListResponse
from app.services.s3_service import S3Service
from app.services.coa_extractor import COAExtractor
try:
    from app.services.ai_extractor import OpenAICOAExtractor
except Exception:
    OpenAICOAExtractor = None  # OpenAI optional

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/vendor-coa", tags=["vendor-coa"])

# Initialize S3 service
s3_service = S3Service()

def upload_file_to_s3(file: UploadFile, folder: str = "vendor-coa") -> str:
    """
    Upload file to S3 and return the file URL
    """
    try:
        # Generate unique filename
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{folder}/{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{file_extension}"
        
        # Reset file pointer to beginning
        file.file.seek(0)
        
        # Upload to S3 using S3Service
        file_url = s3_service.upload_file(
            file.file,
            unique_filename,
            folder=folder,
            content_type=file.content_type or 'application/octet-stream'
        )
        
        if not file_url:
            error_msg = s3_service.last_error or "Unknown error during S3 upload"
            raise HTTPException(status_code=500, detail=f"Error uploading file to S3: {error_msg}")
        
        return file_url
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")

@router.post("/", response_model=VendorCOAResponse)
async def create_vendor_coa(
    vendor_name: str = Form(...),
    lot_batch_number: str = Form(...),
    item_name: str = Form(...),
    item_subcategory: str = Form(...),
    item_type: str = Form(""),  # Accept as string, handle empty string
    date: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Create a new vendor COA record with file upload to S3
    """
    # Validate file type
    allowed_types = [
        'image/jpeg', 
        'image/jpg', 
        'image/png', 
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',  # .docx
        'application/msword',  # .doc
        'application/vnd.ms-excel',  # .xls
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'  # .xlsx
    ]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Allowed formats: JPG, PNG, PDF, DOCX, DOC, XLS, XLSX"
        )
    
    # Check file size (50MB limit)
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    if file_size > 50 * 1024 * 1024:  # 50MB in bytes
        raise HTTPException(
            status_code=400,
            detail="File size exceeds 50MB limit."
        )
    
    # Normalize item_type: convert empty string to None, but keep valid values
    logger.info(f"Received item_type: '{item_type}', type: {type(item_type)}")
    
    normalized_item_type = None
    if item_type and item_type.strip():
        item_type_cleaned = item_type.strip().upper()  # Convert to uppercase
        if item_type_cleaned in ['RM', 'PM']:
            normalized_item_type = item_type_cleaned
        else:
            logger.warning(f"Invalid item_type value: '{item_type_cleaned}'")
    
    logger.info(f"Normalized item_type: {normalized_item_type}")
    
    # Upload file to S3
    file_url = upload_file_to_s3(file)
    
    # Create database record
    db_coa = VendorCOA(
        vendor_name=vendor_name,
        lot_batch_number=lot_batch_number,
        item_name=item_name,
        item_subcategory=item_subcategory,
        item_type=normalized_item_type,
        date=date,
        file_name=file.filename,
        file_type=file.content_type,
        file_url=file_url
    )
    
    db.add(db_coa)
    db.commit()
    db.refresh(db_coa)
    
    return db_coa

@router.get("/", response_model=VendorCOAListResponse)
def get_vendor_coa_list(
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 100,
    db: Session = Depends(get_db)
):
    """
    Get list of vendor COA records with optional search
    """
    query = db.query(VendorCOA)
    
    # Apply search filter
    if search:
        search_filter = or_(
            VendorCOA.vendor_name.ilike(f"%{search}%"),
            VendorCOA.lot_batch_number.ilike(f"%{search}%"),
            VendorCOA.item_name.ilike(f"%{search}%"),
            VendorCOA.item_subcategory.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)
    
    # Get total count
    total = query.count()
    
    # Apply pagination and ordering
    records = query.order_by(desc(VendorCOA.created_at))\
                   .offset((page - 1) * page_size)\
                   .limit(page_size)\
                   .all()
    
    return {
        "records": records,
        "total": total,
        "page": page,
        "page_size": page_size
    }

@router.get("/{coa_id}", response_model=VendorCOAResponse)
def get_vendor_coa(coa_id: int, db: Session = Depends(get_db)):
    """
    Get a specific vendor COA record by ID
    """
    coa = db.query(VendorCOA).filter(VendorCOA.id == coa_id).first()
    if not coa:
        raise HTTPException(status_code=404, detail="Vendor COA record not found")
    return coa

@router.post("/extract")
async def extract_coa_data(
    file: UploadFile = File(...),
    mode: Optional[str] = None  # "ai" to force OpenAI, otherwise heuristic-first
):
    """
    Extract vendor name, lot/batch number, and item name from uploaded COA file
    """
    # Validate file type
    allowed_types = [
        'image/jpeg', 
        'image/jpg', 
        'image/png', 
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',  # .docx
        'application/msword',  # .doc
        'application/vnd.ms-excel',  # .xls
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'  # .xlsx
    ]
    
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Allowed formats: JPG, PNG, PDF, DOCX, DOC, XLS, XLSX"
        )
    
    # Check file size (50MB limit)
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    
    if file_size > 50 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="File size exceeds 50MB limit."
        )
    
    try:
        # Read file content
        file_content = await file.read()
        
        # Primary: heuristic extractor
        heuristic = COAExtractor()
        if file.content_type == 'application/pdf':
            heuristic_data = heuristic.extract_from_pdf(file_content)
            heuristic_text = None
            try:
                # Best-effort text for AI fallback
                import PyPDF2, io as _io
                reader = PyPDF2.PdfReader(_io.BytesIO(file_content))
                heuristic_text = reader.pages[0].extract_text() if reader.pages else None
            except Exception:
                heuristic_text = None
        elif file.content_type in ['image/jpeg', 'image/jpg', 'image/png']:
            heuristic_data = heuristic.extract_from_image(file_content)
            heuristic_text = None
        else:
            heuristic_data = {'vendor_name': None, 'lot_batch_number': None, 'item_name': None}
            heuristic_text = None

        # Decide if we should use OpenAI
        use_ai = (mode == 'ai') or not any(heuristic_data.values())

        ai_data = None
        if use_ai and OpenAICOAExtractor is not None:
            try:
                ai = OpenAICOAExtractor()
                if file.content_type == 'application/pdf':
                    ai_data = ai.extract_from_pdf(file_content, fallback_text=heuristic_text)
                elif file.content_type in ['image/jpeg', 'image/jpg', 'image/png']:
                    ai_data = ai.extract_from_imagebytes(file_content, mime=file.content_type)
            except Exception as e:
                logger.error(f"AI extraction error: {e}")
                ai_data = None

        # Helper to validate vendor names (avoid taglines)
        def is_bad_vendor(name: Optional[str]) -> bool:
            if not name:
                return True
            up = name.upper()
            if '|' in name:
                return True
            slogan_keywords = [
                'CONSULTING', 'OUTSOURCE', 'SUPPLY', 'SERVICE', 'SERVICES',
                'CERTIFIED', 'QUALITY', 'MANAGEMENT', 'SYSTEM', 'ISO', '9001', '14001', '22000',
                'GMP', 'HALAL', 'KOSHER'
            ]
            if any(sk in up for sk in slogan_keywords):
                return True
            if sum(ch.isdigit() for ch in name) >= max(3, len(name) // 5):
                return True
            return False

        # Merge results with vendor refinement: prefer AI unless invalid, then heuristic
        final_data = {
            'vendor_name': None,
            'lot_batch_number': None,
            'item_name': None
        }

        ai_vendor = ai_data.get('vendor_name') if ai_data else None
        heur_vendor = heuristic_data.get('vendor_name') if heuristic_data else None
        if ai_vendor and not is_bad_vendor(ai_vendor):
            final_data['vendor_name'] = ai_vendor
        elif heur_vendor and not is_bad_vendor(heur_vendor):
            final_data['vendor_name'] = heur_vendor
        else:
            # last resort, keep whichever present
            final_data['vendor_name'] = ai_vendor or heur_vendor

        # For other fields, prefer AI if present, else heuristic
        final_data['lot_batch_number'] = (ai_data.get('lot_batch_number') if ai_data and ai_data.get('lot_batch_number') else heuristic_data.get('lot_batch_number'))
        final_data['item_name'] = (ai_data.get('item_name') if ai_data and ai_data.get('item_name') else heuristic_data.get('item_name'))

        has_data = any(final_data.values())
        msg = 'Data extracted successfully' if has_data else 'Could not extract data automatically. Please fill manually.'

        # Report source more accurately
        source = 'heuristic'
        if ai_data:
            source = 'heuristic+ai'
            if mode == 'ai' and (ai_vendor and not is_bad_vendor(ai_vendor)):
                source = 'ai'

        return {
            'success': True,
            'data': final_data,
            'message': msg,
            'extraction_success': has_data,
            'source': source
        }
        
    except Exception as e:
        logger.error(f"Error during extraction: {str(e)}")
        return {
            'success': False,
            'data': {
                'vendor_name': None,
                'lot_batch_number': None,
                'item_name': None
            },
            'message': 'Extraction failed. Please fill the fields manually.',
            'extraction_success': False
        }

@router.delete("/{coa_id}")
def delete_vendor_coa(coa_id: int, db: Session = Depends(get_db)):
    """
    Delete a vendor COA record
    """
    coa = db.query(VendorCOA).filter(VendorCOA.id == coa_id).first()
    if not coa:
        raise HTTPException(status_code=404, detail="Vendor COA record not found")
    
    db.delete(coa)
    db.commit()
    
    return {"message": "Vendor COA record deleted successfully"}
