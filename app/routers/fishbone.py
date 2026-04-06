from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from app.core.database import get_db
from app.services.email_service import email_service
import json
from datetime import date
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/fishbone", tags=["Fishbone Analysis"])

# ============================================
# PYDANTIC SCHEMAS
# ============================================

class FishboneCreate(BaseModel):
    complaint_id: Optional[str] = None
    item_category: Optional[str] = None
    item_subcategory: Optional[str] = None
    item_description: Optional[str] = None
    problem_statement: str
    customer_name: Optional[str] = None
    other_customer_name: Optional[str] = None
    date_occurred: Optional[date] = None
    impact_level: str = "medium"
    analysis_date: Optional[date] = None
    created_by: Optional[str] = None
    people_causes: List[str] = []
    process_causes: List[str] = []
    equipment_causes: List[str] = []
    materials_causes: List[str] = []
    environment_causes: List[str] = []
    management_causes: List[str] = []
    action_plan: List[Dict[str, Any]] = []
    preventive_action_plan: List[Dict[str, Any]] = []
    status: str = "draft"
    control_sample_photos: Optional[List[str]] = None
    prepared_by: Optional[str] = None
    approved_by: Optional[str] = None
    capa_prepared_by: Optional[str] = None
    date_approved: Optional[str] = None

class FishboneUpdate(BaseModel):
    complaint_id: Optional[str] = None
    item_category: Optional[str] = None
    item_subcategory: Optional[str] = None
    item_description: Optional[str] = None
    problem_statement: Optional[str] = None
    customer_name: Optional[str] = None
    other_customer_name: Optional[str] = None
    date_occurred: Optional[date] = None
    impact_level: Optional[str] = None
    analysis_date: Optional[date] = None
    created_by: Optional[str] = None
    people_causes: Optional[List[str]] = None
    process_causes: Optional[List[str]] = None
    equipment_causes: Optional[List[str]] = None
    materials_causes: Optional[List[str]] = None
    environment_causes: Optional[List[str]] = None
    management_causes: Optional[List[str]] = None
    action_plan: Optional[List[Dict[str, Any]]] = None
    preventive_action_plan: Optional[List[Dict[str, Any]]] = None
    status: Optional[str] = None
    control_sample_photos: Optional[List[str]] = None
    prepared_by: Optional[str] = None
    approved_by: Optional[str] = None
    capa_prepared_by: Optional[str] = None
    date_approved: Optional[str] = None

# ============================================
# HELPER FUNCTIONS
# ============================================

def serialize_fishbone(row) -> dict:
    """Convert database row to dictionary with proper JSON handling"""
    if row is None:
        return None
    
    result = dict(row._mapping)
    
    # Convert date objects to strings
    if result.get('date_occurred'):
        result['date_occurred'] = result['date_occurred'].isoformat()
    if result.get('analysis_date'):
        result['analysis_date'] = result['analysis_date'].isoformat()
    if result.get('date_approved'):
        result['date_approved'] = result['date_approved'].isoformat() if hasattr(result['date_approved'], 'isoformat') else str(result['date_approved'])
    if result.get('created_at'):
        result['created_at'] = result['created_at'].isoformat()
    if result.get('updated_at'):
        result['updated_at'] = result['updated_at'].isoformat()
    
    return result

def get_table_name(company: str) -> str:
    """Get table name based on company code"""
    return f"{company.lower()}_fishbone_analysis"

# ============================================
# API ENDPOINTS
# ============================================

@router.get("/")
def get_all_fishbone(
    company: str = Query(..., description="Company code (CFPL or CDPL)"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get all fishbone analyses with pagination and filtering
    """
    table_name = get_table_name(company)
    offset = (page - 1) * limit
    
    # Build WHERE clause
    where_conditions = []
    params = {"limit": limit, "offset": offset}
    
    if status:
        where_conditions.append("status = :status")
        params["status"] = status
    
    if search:
        where_conditions.append("""
            (problem_statement ILIKE :search 
             OR complaint_id ILIKE :search 
             OR fishbone_number ILIKE :search)
        """)
        params["search"] = f"%{search}%"
    
    where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
    
    # Get total count
    count_query = text(f"""
        SELECT COUNT(*) as total
        FROM {table_name}
        WHERE {where_clause}
    """)
    total = db.execute(count_query, params).fetchone()[0]
    
    # Get data
    query = text(f"""
        SELECT 
            id,
            fishbone_number,
            complaint_id,
            item_category,
            item_subcategory,
            item_description,
            problem_statement,
            customer_name,
            impact_level,
            status,
            created_by,
            analysis_date,
            created_at,
            updated_at
        FROM {table_name}
        WHERE {where_clause}
        ORDER BY created_at DESC
        LIMIT :limit OFFSET :offset
    """)
    
    result = db.execute(query, params)
    data = [serialize_fishbone(row) for row in result]
    
    return {
        "data": data,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit
    }

@router.get("/{fishbone_id}")
def get_fishbone_by_id(
    fishbone_id: int,
    company: str = Query(..., description="Company code (CFPL or CDPL)"),
    db: Session = Depends(get_db)
):
    """
    Get single fishbone analysis by ID with all details
    """
    table_name = get_table_name(company)
    
    query = text(f"""
        SELECT * FROM {table_name}
        WHERE id = :id
    """)
    
    result = db.execute(query, {"id": fishbone_id}).fetchone()
    
    if not result:
        raise HTTPException(status_code=404, detail="Fishbone analysis not found")
    
    return serialize_fishbone(result)

@router.post("/")
def create_fishbone(
    fishbone: FishboneCreate,
    company: str = Query(..., description="Company code (CFPL or CDPL)"),
    db: Session = Depends(get_db)
):
    """
    Create new fishbone analysis
    """
    table_name = get_table_name(company)
    
    # Generate fishbone number
    fishbone_number_query = text("SELECT generate_fishbone_number(:company)")
    fishbone_number = db.execute(
        fishbone_number_query, 
        {"company": company.upper()}
    ).fetchone()[0]
    
    # Convert lists to JSON strings
    data = fishbone.dict()
    data['fishbone_number'] = fishbone_number
    
    # Convert date objects to strings if they exist
    if data.get('date_occurred'):
        data['date_occurred'] = data['date_occurred'].isoformat()
    if data.get('analysis_date'):
        data['analysis_date'] = data['analysis_date'].isoformat()
    
    # Convert lists to JSON
    for field in ['people_causes', 'process_causes', 'equipment_causes', 
                  'materials_causes', 'environment_causes', 'management_causes']:
        data[field] = json.dumps(data[field])
    
    data['action_plan'] = json.dumps(data['action_plan'])
    data['preventive_action_plan'] = json.dumps(data['preventive_action_plan'])
    
    # Convert control_sample_photos to JSON if present
    if data.get('control_sample_photos'):
        data['control_sample_photos'] = json.dumps(data['control_sample_photos'])
    
    # Build INSERT query
    columns = ', '.join(data.keys())
    placeholders = ', '.join([f':{key}' for key in data.keys()])
    
    query = text(f"""
        INSERT INTO {table_name} ({columns})
        VALUES ({placeholders})
        RETURNING id, fishbone_number
    """)
    
    result = db.execute(query, data)
    db.commit()
    
    row = result.fetchone()
    
    # Send email notification to yash@candorfoods.in
    try:
        email_service.send_fishbone_created_notification(
            fishbone_id=row[0],
            complaint_id=fishbone.complaint_id or "N/A",
            company_code=company,
            created_by=fishbone.created_by or "system"
        )
    except Exception as email_error:
        # Log but don't fail the fishbone creation
        logger.error(f"Failed to send Fishbone notification email: {str(email_error)}")
    
    return {
        "message": "Fishbone analysis created successfully",
        "id": row[0],
        "fishbone_number": row[1]
    }

@router.put("/{fishbone_id}")
def update_fishbone(
    fishbone_id: int,
    fishbone: FishboneUpdate,
    company: str = Query(..., description="Company code (CFPL or CDPL)"),
    db: Session = Depends(get_db)
):
    """
    Update existing fishbone analysis
    """
    table_name = get_table_name(company)
    
    # Get only non-None fields
    data = {k: v for k, v in fishbone.dict().items() if v is not None}
    
    if not data:
        raise HTTPException(status_code=400, detail="No data to update")
    
    # Convert date objects to strings
    if data.get('date_occurred'):
        data['date_occurred'] = data['date_occurred'].isoformat()
    if data.get('analysis_date'):
        data['analysis_date'] = data['analysis_date'].isoformat()
    
    # Convert lists to JSON
    for field in ['people_causes', 'process_causes', 'equipment_causes', 
                  'materials_causes', 'environment_causes', 'management_causes']:
        if field in data:
            data[field] = json.dumps(data[field])
    
    if 'action_plan' in data:
        data['action_plan'] = json.dumps(data['action_plan'])
    
    if 'preventive_action_plan' in data:
        data['preventive_action_plan'] = json.dumps(data['preventive_action_plan'])
    
    # Convert control_sample_photos to JSON if present
    if 'control_sample_photos' in data and data['control_sample_photos']:
        data['control_sample_photos'] = json.dumps(data['control_sample_photos'])
    
    # Build UPDATE query
    set_clause = ', '.join([f"{key} = :{key}" for key in data.keys()])
    data['id'] = fishbone_id
    
    query = text(f"""
        UPDATE {table_name}
        SET {set_clause}
        WHERE id = :id
        RETURNING id
    """)
    
    result = db.execute(query, data)
    db.commit()
    
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Fishbone analysis not found")
    
    return {
        "message": "Fishbone analysis updated successfully",
        "id": fishbone_id
    }

@router.delete("/{fishbone_id}")
def delete_fishbone(
    fishbone_id: int,
    company: str = Query(..., description="Company code (CFPL or CDPL)"),
    db: Session = Depends(get_db)
):
    """
    Delete fishbone analysis
    """
    table_name = get_table_name(company)
    
    query = text(f"""
        DELETE FROM {table_name}
        WHERE id = :id
        RETURNING id
    """)
    
    result = db.execute(query, {"id": fishbone_id})
    db.commit()
    
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Fishbone analysis not found")
    
    return {
        "message": "Fishbone analysis deleted successfully",
        "id": fishbone_id
    }

@router.get("/by-complaint/{complaint_id}")
def get_fishbone_by_complaint(
    complaint_id: str,
    company: str = Query(..., description="Company code (CFPL or CDPL)"),
    db: Session = Depends(get_db)
):
    """
    Get fishbone analyses linked to a specific complaint
    """
    table_name = get_table_name(company)
    
    query = text(f"""
        SELECT * FROM {table_name}
        WHERE complaint_id = :complaint_id
        ORDER BY created_at DESC
    """)
    
    result = db.execute(query, {"complaint_id": complaint_id})
    data = [serialize_fishbone(row) for row in result]
    
    return {"data": data, "total": len(data)}
