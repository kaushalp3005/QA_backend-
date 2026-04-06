from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional
import json
from datetime import datetime

from app.core.database import get_db
from app.schemas.rca import RCACreate, RCAUpdate, RCAResponse, RCAListResponse
from app.services.email_service import email_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rca", tags=["RCA/CAPA"])

# ============================================
# Helper function to get table name based on company
# ============================================

def get_table_name(company: str) -> str:
    """Get the appropriate table name based on company"""
    if company.upper() == "CDPL":
        return "cdpl_rca_capa"
    elif company.upper() == "CFPL":
        return "cfpl_rca_capa"
    else:
        raise HTTPException(status_code=400, detail=f"Invalid company: {company}")

# ============================================
# Generate RCA Number
# ============================================

@router.get("/generate-number")
def generate_rca_number(
    company: str = Query(..., description="Company name (CDPL or CFPL)"),
    db: Session = Depends(get_db)
):
    """Generate next RCA number in format RCA-YYYY-MM-0001"""
    
    table_name = get_table_name(company)
    
    # Get current year and month
    now = datetime.now()
    year = now.strftime("%Y")
    month = now.strftime("%m")
    prefix = f"RCA-{year}-{month}-"
    
    # Get the highest number for current month
    query = text(f"""
        SELECT rca_number 
        FROM {table_name}
        WHERE rca_number LIKE :prefix || '%'
        ORDER BY rca_number DESC
        LIMIT 1
    """)
    
    result = db.execute(query, {"prefix": prefix}).fetchone()
    
    if result and result[0]:
        # Extract the sequence number and increment
        last_number = result[0]
        last_seq = int(last_number.split('-')[-1])
        new_seq = last_seq + 1
    else:
        # First RCA of the month
        new_seq = 1
    
    # Format with leading zeros
    rca_number = f"{prefix}{new_seq:04d}"
    
    return {"rcaNumber": rca_number}

def serialize_datetime(row_dict: dict) -> dict:
    """Convert datetime objects to ISO format strings and parse JSON fields"""
    if row_dict.get('created_at'):
        row_dict['created_at'] = row_dict['created_at'].isoformat()
    if row_dict.get('updated_at'):
        row_dict['updated_at'] = row_dict['updated_at'].isoformat()
    
    # Parse JSON string fields to Python objects
    if row_dict.get('action_plan'):
        if isinstance(row_dict['action_plan'], str):
            try:
                row_dict['action_plan'] = json.loads(row_dict['action_plan'])
            except (json.JSONDecodeError, TypeError):
                row_dict['action_plan'] = []
        elif row_dict['action_plan'] is None:
            row_dict['action_plan'] = []
    else:
        row_dict['action_plan'] = []
    
    if row_dict.get('preventive_action_plan'):
        if isinstance(row_dict['preventive_action_plan'], str):
            try:
                row_dict['preventive_action_plan'] = json.loads(row_dict['preventive_action_plan'])
            except (json.JSONDecodeError, TypeError):
                row_dict['preventive_action_plan'] = []
        elif row_dict['preventive_action_plan'] is None:
            row_dict['preventive_action_plan'] = []
    else:
        row_dict['preventive_action_plan'] = []
    
    return row_dict

# ============================================
# CREATE RCA/CAPA
# ============================================

@router.post("/", response_model=RCAResponse)
def create_rca(
    rca_data: RCACreate,
    company: str = Query(..., description="Company name (CDPL or CFPL)"),
    db: Session = Depends(get_db)
):
    """Create a new RCA/CAPA record"""
    
    table_name = get_table_name(company)
    
    # Business validation: Require all 5 Whys and Root Cause Description
    missing_whys = []
    for idx, val in enumerate([rca_data.why1, rca_data.why2, rca_data.why3, rca_data.why4, rca_data.why5], start=1):
        if not (val and str(val).strip()):
            missing_whys.append(f"why{idx}")
    if missing_whys or not (rca_data.rootCauseDescription and str(rca_data.rootCauseDescription).strip()):
        details = {
            "missing_whys": missing_whys,
            "missing_root_cause_description": not (rca_data.rootCauseDescription and str(rca_data.rootCauseDescription).strip())
        }
        raise HTTPException(status_code=400, detail={
            "message": "All 5 Whys and Root Cause Summary are required",
            "details": details
        })
    
    # Convert action_plan to JSON string
    action_plan_json = json.dumps([item.dict() for item in rca_data.actionPlan]) if rca_data.actionPlan else '[]'
    
    # Convert preventive_action_plan to JSON string
    preventive_action_plan_json = json.dumps([item.dict() for item in rca_data.preventiveActionPlan]) if rca_data.preventiveActionPlan else '[]'
    
    # Convert control_sample_photos to JSON string
    control_sample_photos_json = json.dumps(rca_data.controlSamplePhotos) if rca_data.controlSamplePhotos else None
    
    query = f"""
        INSERT INTO {table_name} (
            rca_number, complaint_id, date_of_report,
            item_category, item_subcategory, item_description,
            summary_of_incident, date_of_packing, date_of_complaint_receive, batch_code,
            name_of_customer, name_of_customer_other, phone_no_of_customer, email_of_customer,
            customer_sustain_injury, description_of_injury,
            product_prepared_at_candor, other_details_for_investigation,
            problem_category, severity,
            immediate_actions, problem_description, when_discovered, where_discovered, who_discovered,
            problem_statement,
            why1, why1_cause_category, why1_cause_details, why1_cause_details_other, why1_standard_exists, why1_applied,
            why2, why2_cause_category, why2_cause_details, why2_cause_details_other, why2_standard_exists, why2_applied,
            why3, why3_cause_category, why3_cause_details, why3_cause_details_other, why3_standard_exists, why3_applied,
            why4, why4_cause_category, why4_cause_details, why4_cause_details_other, why4_standard_exists, why4_applied,
            why5, why5_cause_category, why5_cause_details, why5_cause_details_other, why5_standard_exists, why5_applied,
            source, possible_cause, root_cause_description,
            action_plan, preventive_action_plan,
            prepared_by, capa_prepared_by, approved_by, date_approved,
            control_sample_photos,
            created_by
        ) VALUES (
            :rca_number, :complaint_id, :date_of_report,
            :item_category, :item_subcategory, :item_description,
            :summary_of_incident, :date_of_packing, :date_of_complaint_receive, :batch_code,
            :name_of_customer, :name_of_customer_other, :phone_no_of_customer, :email_of_customer,
            :customer_sustain_injury, :description_of_injury,
            :product_prepared_at_candor, :other_details_for_investigation,
            :problem_category, :severity,
            :immediate_actions, :problem_description, :when_discovered, :where_discovered, :who_discovered,
            :problem_statement,
            :why1, :why1_cause_category, :why1_cause_details, :why1_cause_details_other, :why1_standard_exists, :why1_applied,
            :why2, :why2_cause_category, :why2_cause_details, :why2_cause_details_other, :why2_standard_exists, :why2_applied,
            :why3, :why3_cause_category, :why3_cause_details, :why3_cause_details_other, :why3_standard_exists, :why3_applied,
            :why4, :why4_cause_category, :why4_cause_details, :why4_cause_details_other, :why4_standard_exists, :why4_applied,
            :why5, :why5_cause_category, :why5_cause_details, :why5_cause_details_other, :why5_standard_exists, :why5_applied,
            :source, :possible_cause, :root_cause_description,
            :action_plan, :preventive_action_plan,
            :prepared_by, :capa_prepared_by, :approved_by, :date_approved,
            :control_sample_photos,
            :created_by
        )
        RETURNING *
    """
    
    values = {
        "rca_number": rca_data.rcaNumber,
        "complaint_id": rca_data.complaintId,
        "date_of_report": rca_data.dateOfReport,
        "item_category": rca_data.itemCategory,
        "item_subcategory": rca_data.itemSubcategory,
        "item_description": rca_data.itemDescription,
        "summary_of_incident": rca_data.summaryOfIncident,
        "date_of_packing": rca_data.dateOfPacking,
        "date_of_complaint_receive": rca_data.dateOfComplaintReceive,
        "batch_code": rca_data.batchCode,
        "name_of_customer": rca_data.nameOfCustomer,
        "name_of_customer_other": rca_data.nameOfCustomerOther,
        "phone_no_of_customer": rca_data.phoneNoOfCustomer,
        "email_of_customer": rca_data.emailOfCustomer,
        "customer_sustain_injury": rca_data.customerSustainInjury,
        "description_of_injury": rca_data.descriptionOfInjury,
        "product_prepared_at_candor": rca_data.productPreparedAtCandor,
        "other_details_for_investigation": rca_data.otherDetailsForInvestigation,
        "problem_category": rca_data.problemCategory,
        "severity": rca_data.severity,
        "immediate_actions": rca_data.immediateActions,
        "problem_description": rca_data.problemDescription,
        "when_discovered": rca_data.whenDiscovered,
        "where_discovered": rca_data.whereDiscovered,
        "who_discovered": rca_data.whoDiscovered,
        "problem_statement": rca_data.problemStatement,
        "why1": rca_data.why1,
        "why1_cause_category": rca_data.why1CauseCategory,
        "why1_cause_details": rca_data.why1CauseDetails,
        "why1_cause_details_other": rca_data.why1CauseDetailsOther,
        "why1_standard_exists": rca_data.why1StandardExists,
        "why1_applied": rca_data.why1Applied,
        "why2": rca_data.why2,
        "why2_cause_category": rca_data.why2CauseCategory,
        "why2_cause_details": rca_data.why2CauseDetails,
        "why2_cause_details_other": rca_data.why2CauseDetailsOther,
        "why2_standard_exists": rca_data.why2StandardExists,
        "why2_applied": rca_data.why2Applied,
        "why3": rca_data.why3,
        "why3_cause_category": rca_data.why3CauseCategory,
        "why3_cause_details": rca_data.why3CauseDetails,
        "why3_cause_details_other": rca_data.why3CauseDetailsOther,
        "why3_standard_exists": rca_data.why3StandardExists,
        "why3_applied": rca_data.why3Applied,
        "why4": rca_data.why4,
        "why4_cause_category": rca_data.why4CauseCategory,
        "why4_cause_details": rca_data.why4CauseDetails,
        "why4_cause_details_other": rca_data.why4CauseDetailsOther,
        "why4_standard_exists": rca_data.why4StandardExists,
        "why4_applied": rca_data.why4Applied,
        "why5": rca_data.why5,
        "why5_cause_category": rca_data.why5CauseCategory,
        "why5_cause_details": rca_data.why5CauseDetails,
        "why5_cause_details_other": rca_data.why5CauseDetailsOther,
        "why5_standard_exists": rca_data.why5StandardExists,
        "why5_applied": rca_data.why5Applied,
        "source": rca_data.source,
        "possible_cause": rca_data.possibleCause,
        "root_cause_description": rca_data.rootCauseDescription,
        "action_plan": action_plan_json,
        "preventive_action_plan": preventive_action_plan_json,
        "prepared_by": rca_data.preparedBy,
        "capa_prepared_by": rca_data.capaPreparedBy,
        "approved_by": rca_data.approvedBy,
        "date_approved": rca_data.dateApproved,
        "control_sample_photos": control_sample_photos_json,
        "created_by": "system"
    }
    
    result = db.execute(text(query), values)
    db.commit()
    
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=500, detail="Failed to create RCA/CAPA record")
    
    # Send email notification to yash@candorfoods.in
    try:
        rca_row = dict(row._mapping)
        email_service.send_rca_created_notification(
            rca_id=rca_row.get('id'),
            complaint_id=rca_data.complaintId,
            root_cause=rca_data.rootCauseDescription or "N/A",
            company_code=company,
            created_by=rca_data.createdBy or "system"
        )
    except Exception as email_error:
        # Log but don't fail the RCA creation
        logger.error(f"Failed to send RCA notification email: {str(email_error)}")
    
    return serialize_datetime(dict(row._mapping))

# ============================================
# GET ALL RCA/CAPA (with pagination)
# ============================================

@router.get("/", response_model=RCAListResponse)
def get_all_rca(
    company: str = Query(..., description="Company name (CDPL or CFPL)"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search by RCA number or complaint ID"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    db: Session = Depends(get_db)
):
    """Get all RCA/CAPA records with pagination and filters"""
    
    table_name = get_table_name(company)
    offset = (page - 1) * limit
    
    # Build WHERE clause
    where_conditions = []
    if search:
        where_conditions.append(f"(rca_number ILIKE '%{search}%' OR complaint_id ILIKE '%{search}%')")
    if severity:
        where_conditions.append(f"severity = '{severity}'")
    
    where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
    
    # Get total count
    count_query = text(f"SELECT COUNT(*) FROM {table_name} WHERE {where_clause}")
    count_result = db.execute(count_query)
    total = count_result.scalar()
    
    # Get paginated data
    data_query = text(f"""
        SELECT * FROM {table_name}
        WHERE {where_clause}
        ORDER BY created_at DESC
        LIMIT :limit OFFSET :offset
    """)
    
    result = db.execute(data_query, {"limit": limit, "offset": offset})
    rows = result.fetchall()
    
    data = [serialize_datetime(dict(row._mapping)) for row in rows]
    
    return {
        "data": data,
        "total": total,
        "page": page,
        "limit": limit,
        "totalPages": (total + limit - 1) // limit
    }

# ============================================
# GET RCA/CAPA BY ID
# ============================================

@router.get("/{rca_id}", response_model=RCAResponse)
def get_rca_by_id(
    rca_id: int,
    company: str = Query(..., description="Company name (CDPL or CFPL)"),
    db: Session = Depends(get_db)
):
    """Get a specific RCA/CAPA record by ID"""
    
    table_name = get_table_name(company)
    
    query = text(f"SELECT * FROM {table_name} WHERE id = :rca_id")
    result = db.execute(query, {"rca_id": rca_id})
    row = result.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail=f"RCA/CAPA record with ID {rca_id} not found")
    
    return serialize_datetime(dict(row._mapping))

# ============================================
# UPDATE RCA/CAPA
# ============================================

@router.put("/{rca_id}", response_model=RCAResponse)
def update_rca(
    rca_id: int,
    rca_data: RCAUpdate,
    company: str = Query(..., description="Company name (CDPL or CFPL)"),
    db: Session = Depends(get_db)
):
    """Update an existing RCA/CAPA record"""
    
    table_name = get_table_name(company)
    
    # Check if record exists
    check_query = text(f"SELECT id FROM {table_name} WHERE id = :rca_id")
    check_result = db.execute(check_query, {"rca_id": rca_id})
    if not check_result.fetchone():
        raise HTTPException(status_code=404, detail=f"RCA/CAPA record with ID {rca_id} not found")
    
    # Build UPDATE query dynamically
    update_fields = []
    values = {"rca_id": rca_id, "updated_by": "system"}
    
    # Map Pydantic field names to database column names
    field_mapping = {
        "dateOfReport": "date_of_report",
        "dateInitiated": "date_initiated",
        "initiatedBy": "initiated_by",
        "itemCategory": "item_category",
        "itemSubcategory": "item_subcategory",
        "itemDescription": "item_description",
        "summaryOfIncident": "summary_of_incident",
        "dateOfPacking": "date_of_packing",
        "dateOfComplaintReceive": "date_of_complaint_receive",
        "batchCode": "batch_code",
        "nameOfCustomer": "name_of_customer",
        "nameOfCustomerOther": "name_of_customer_other",
        "phoneNoOfCustomer": "phone_no_of_customer",
        "emailOfCustomer": "email_of_customer",
        "customerSustainInjury": "customer_sustain_injury",
        "descriptionOfInjury": "description_of_injury",
        "productPreparedAtCandor": "product_prepared_at_candor",
        "otherDetailsForInvestigation": "other_details_for_investigation",
        "problemCategory": "problem_category",
        "teamLeader": "team_leader",
        "teamMembers": "team_members",
        "immediateActions": "immediate_actions",
        "problemDescription": "problem_description",
        "whenDiscovered": "when_discovered",
        "whereDiscovered": "where_discovered",
        "whoDiscovered": "who_discovered",
        "problemStatement": "problem_statement",
        "why1CauseCategory": "why1_cause_category",
        "why1CauseDetails": "why1_cause_details",
        "why1CauseDetailsOther": "why1_cause_details_other",
        "why1StandardExists": "why1_standard_exists",
        "why1Applied": "why1_applied",
        "why2CauseCategory": "why2_cause_category",
        "why2CauseDetails": "why2_cause_details",
        "why2CauseDetailsOther": "why2_cause_details_other",
        "why2StandardExists": "why2_standard_exists",
        "why2Applied": "why2_applied",
        "why3CauseCategory": "why3_cause_category",
        "why3CauseDetails": "why3_cause_details",
        "why3CauseDetailsOther": "why3_cause_details_other",
        "why3StandardExists": "why3_standard_exists",
        "why3Applied": "why3_applied",
        "why4CauseCategory": "why4_cause_category",
        "why4CauseDetails": "why4_cause_details",
        "why4CauseDetailsOther": "why4_cause_details_other",
        "why4StandardExists": "why4_standard_exists",
        "why4Applied": "why4_applied",
        "why5CauseCategory": "why5_cause_category",
        "why5CauseDetails": "why5_cause_details",
        "why5CauseDetailsOther": "why5_cause_details_other",
        "why5StandardExists": "why5_standard_exists",
        "why5Applied": "why5_applied",
        "possibleCause": "possible_cause",
        "rootCauseDescription": "root_cause_description",
        "actionPlan": "action_plan",
        "preventiveActionPlan": "preventive_action_plan",
        "preparedBy": "prepared_by",
        "capaPreparedBy": "capa_prepared_by",
        "approvedBy": "approved_by",
        "dateApproved": "date_approved",
        "controlSamplePhotos": "control_sample_photos",
    }
    
    # Handle both dict and Pydantic model
    if isinstance(rca_data, dict):
        data_dict = {k: v for k, v in rca_data.items() if v is not None}
    else:
        data_dict = rca_data.dict(exclude_unset=True)
    
    for field_name, field_value in data_dict.items():
        if field_value is not None:
            db_column = field_mapping.get(field_name, field_name)
            
            # Special handling for JSON fields
            if field_name == "actionPlan":
                if isinstance(field_value, list):
                    field_value = json.dumps([item.dict() if hasattr(item, 'dict') else item for item in field_value])
            elif field_name == "preventiveActionPlan":
                if isinstance(field_value, list):
                    field_value = json.dumps([item.dict() if hasattr(item, 'dict') else item for item in field_value])
            elif field_name == "teamMembers":
                field_value = json.dumps(field_value)
            elif field_name == "controlSamplePhotos":
                if isinstance(field_value, list):
                    field_value = json.dumps(field_value)
            
            update_fields.append(f"{db_column} = :{db_column}")
            values[db_column] = field_value
    
    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    update_fields.append("updated_by = :updated_by")
    
    query = text(f"""
        UPDATE {table_name}
        SET {', '.join(update_fields)}
        WHERE id = :rca_id
        RETURNING *
    """)
    
    result = db.execute(query, values)
    db.commit()
    
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=500, detail="Failed to update RCA/CAPA record")
    
    return serialize_datetime(dict(row._mapping))

# ============================================
# DELETE RCA/CAPA
# ============================================

@router.delete("/{rca_id}")
def delete_rca(
    rca_id: int,
    company: str = Query(..., description="Company name (CDPL or CFPL)"),
    db: Session = Depends(get_db)
):
    """Delete an RCA/CAPA record"""
    
    table_name = get_table_name(company)
    
    # Check if record exists
    check_query = text(f"SELECT id FROM {table_name} WHERE id = :rca_id")
    check_result = db.execute(check_query, {"rca_id": rca_id})
    if not check_result.fetchone():
        raise HTTPException(status_code=404, detail=f"RCA/CAPA record with ID {rca_id} not found")
    
    # Delete the record
    delete_query = text(f"DELETE FROM {table_name} WHERE id = :rca_id")
    db.execute(delete_query, {"rca_id": rca_id})
    db.commit()
    
    return {"message": f"RCA/CAPA record {rca_id} deleted successfully"}
