from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Literal
from datetime import date

# ============================================
# Action Plan Item Schema
# ============================================

class ActionPlanItem(BaseModel):
    srNo: int
    challenges: str
    actionPoints: str
    responsibility: str
    trafficLightStatus: Literal['completed', 'on_schedule', 'delayed']
    startDate: Optional[str] = None
    completionDate: Optional[str] = None

# ============================================
# RCA Create Schema (Request Body)
# ============================================

class RCACreate(BaseModel):
    # Basic Information
    rcaNumber: str = Field(..., alias="rca_number")
    complaintId: str = Field(..., alias="complaint_id")
    dateOfReport: Optional[date] = Field(None, alias="date_of_report")
    itemCategory: Optional[str] = Field(None, alias="item_category")
    itemSubcategory: Optional[str] = Field(None, alias="item_subcategory")
    itemDescription: Optional[str] = Field(None, alias="item_description")
    
    # Incident Details
    summaryOfIncident: Optional[str] = Field(None, alias="summary_of_incident")
    dateOfPacking: Optional[date] = Field(None, alias="date_of_packing")
    dateOfComplaintReceive: Optional[date] = Field(None, alias="date_of_complaint_receive")
    batchCode: Optional[str] = Field(None, alias="batch_code")
    
    # Customer Information
    nameOfCustomer: Optional[str] = Field(None, alias="name_of_customer")
    nameOfCustomerOther: Optional[str] = Field(None, alias="name_of_customer_other")
    phoneNoOfCustomer: Optional[str] = Field(None, alias="phone_no_of_customer")
    emailOfCustomer: Optional[str] = Field(None, alias="email_of_customer")
    
    # Injury Information
    customerSustainInjury: Optional[Literal['yes', 'no']] = Field(None, alias="customer_sustain_injury")
    descriptionOfInjury: Optional[str] = Field(None, alias="description_of_injury")
    
    # Food Product Details
    productPreparedAtCandor: Optional[Literal['yes', 'no']] = Field(None, alias="product_prepared_at_candor")
    otherDetailsForInvestigation: Optional[str] = Field(None, alias="other_details_for_investigation")
    
    # Problem Definition
    problemCategory: Optional[Literal['quality', 'safety', 'process', 'equipment', 'environmental', 'other']] = Field(None, alias="problem_category")
    severity: Optional[Literal['low', 'medium', 'high', 'critical']] = Field(None, alias="severity")
    
    # Problem Analysis
    immediateActions: Optional[str] = Field(None, alias="immediate_actions")
    problemDescription: Optional[str] = Field(None, alias="problem_description")
    whenDiscovered: Optional[str] = Field(None, alias="when_discovered")
    whereDiscovered: Optional[str] = Field(None, alias="where_discovered")
    whoDiscovered: Optional[str] = Field(None, alias="who_discovered")
    
    # Root Cause Analysis (5 Whys Method)
    problemStatement: Optional[str] = Field(None, alias="problem_statement")
    
    # Why 1
    why1: Optional[str] = None
    why1CauseCategory: Optional[str] = Field(None, alias="why1_cause_category")
    why1CauseDetails: Optional[str] = Field(None, alias="why1_cause_details")
    why1CauseDetailsOther: Optional[str] = Field(None, alias="why1_cause_details_other")
    why1StandardExists: Optional[str] = Field(None, alias="why1_standard_exists")
    why1Applied: Optional[str] = Field(None, alias="why1_applied")
    
    # Why 2
    why2: Optional[str] = None
    why2CauseCategory: Optional[str] = Field(None, alias="why2_cause_category")
    why2CauseDetails: Optional[str] = Field(None, alias="why2_cause_details")
    why2CauseDetailsOther: Optional[str] = Field(None, alias="why2_cause_details_other")
    why2StandardExists: Optional[str] = Field(None, alias="why2_standard_exists")
    why2Applied: Optional[str] = Field(None, alias="why2_applied")
    
    # Why 3
    why3: Optional[str] = None
    why3CauseCategory: Optional[str] = Field(None, alias="why3_cause_category")
    why3CauseDetails: Optional[str] = Field(None, alias="why3_cause_details")
    why3CauseDetailsOther: Optional[str] = Field(None, alias="why3_cause_details_other")
    why3StandardExists: Optional[str] = Field(None, alias="why3_standard_exists")
    why3Applied: Optional[str] = Field(None, alias="why3_applied")
    
    # Why 4
    why4: Optional[str] = None
    why4CauseCategory: Optional[str] = Field(None, alias="why4_cause_category")
    why4CauseDetails: Optional[str] = Field(None, alias="why4_cause_details")
    why4CauseDetailsOther: Optional[str] = Field(None, alias="why4_cause_details_other")
    why4StandardExists: Optional[str] = Field(None, alias="why4_standard_exists")
    why4Applied: Optional[str] = Field(None, alias="why4_applied")
    
    # Why 5
    why5: Optional[str] = None
    why5CauseCategory: Optional[str] = Field(None, alias="why5_cause_category")
    why5CauseDetails: Optional[str] = Field(None, alias="why5_cause_details")
    why5CauseDetailsOther: Optional[str] = Field(None, alias="why5_cause_details_other")
    why5StandardExists: Optional[str] = Field(None, alias="why5_standard_exists")
    why5Applied: Optional[str] = Field(None, alias="why5_applied")
    
    # Summary and Corrective Actions
    source: Optional[str] = None
    possibleCause: Optional[str] = Field(None, alias="possible_cause")
    rootCauseDescription: Optional[str] = Field(None, alias="root_cause_description")
    
    # Action Plan - Corrective Actions
    actionPlan: Optional[List[ActionPlanItem]] = Field(default_factory=list, alias="action_plan")
    
    # Preventive Action Plan
    preventiveActionPlan: Optional[List[ActionPlanItem]] = Field(default_factory=list, alias="preventive_action_plan")
    
    # Approval
    preparedBy: Optional[str] = Field(None, alias="prepared_by")
    capaPreparedBy: Optional[str] = Field(None, alias="capa_prepared_by")
    approvedBy: Optional[str] = Field(None, alias="approved_by")
    dateApproved: Optional[date] = Field(None, alias="date_approved")
    
    # Control Sample Photos
    controlSamplePhotos: Optional[List[str]] = Field(default_factory=list, alias="control_sample_photos")

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "rca_number": "RCA-2025-001",
                "complaint_id": "CCNFS-2025-10-001",
                "date_of_report": "2025-01-15",
                "item_category": "FOOD",
                "item_description": "Sample Product",
                "problem_statement": "Quality issue detected",
                "severity": "high",
                "action_plan": [
                    {
                        "srNo": 1,
                        "challenges": "Quality control issue",
                        "actionPoints": "Implement new checks",
                        "responsibility": "QA Team",
                        "trafficLightStatus": "on_schedule",
                        "startDate": "2025-01-20",
                        "completionDate": "2025-02-20"
                    }
                ]
            }
        }

# ============================================
# RCA Update Schema
# ============================================

class RCAUpdate(BaseModel):
    # Basic Information
    dateOfReport: Optional[date] = Field(None, alias="date_of_report")
    dateInitiated: Optional[date] = Field(None, alias="date_initiated")
    initiatedBy: Optional[str] = Field(None, alias="initiated_by")
    itemCategory: Optional[str] = Field(None, alias="item_category")
    itemSubcategory: Optional[str] = Field(None, alias="item_subcategory")
    itemDescription: Optional[str] = Field(None, alias="item_description")
    
    # Incident Details
    summaryOfIncident: Optional[str] = Field(None, alias="summary_of_incident")
    dateOfPacking: Optional[date] = Field(None, alias="date_of_packing")
    dateOfComplaintReceive: Optional[date] = Field(None, alias="date_of_complaint_receive")
    batchCode: Optional[str] = Field(None, alias="batch_code")
    
    # Customer Information
    nameOfCustomer: Optional[str] = Field(None, alias="name_of_customer")
    nameOfCustomerOther: Optional[str] = Field(None, alias="name_of_customer_other")
    phoneNoOfCustomer: Optional[str] = Field(None, alias="phone_no_of_customer")
    emailOfCustomer: Optional[str] = Field(None, alias="email_of_customer")
    
    # Injury Information
    customerSustainInjury: Optional[Literal['yes', 'no']] = Field(None, alias="customer_sustain_injury")
    descriptionOfInjury: Optional[str] = Field(None, alias="description_of_injury")
    
    # Food Product Details
    productPreparedAtCandor: Optional[Literal['yes', 'no']] = Field(None, alias="product_prepared_at_candor")
    otherDetailsForInvestigation: Optional[str] = Field(None, alias="other_details_for_investigation")
    
    # Problem Definition
    problemCategory: Optional[Literal['quality', 'safety', 'process', 'equipment', 'environmental', 'other']] = Field(None, alias="problem_category")
    severity: Optional[Literal['low', 'medium', 'high', 'critical']] = Field(None, alias="severity")
    
    # Investigation Team
    teamLeader: Optional[str] = Field(None, alias="team_leader")
    teamMembers: Optional[List[str]] = Field(None, alias="team_members")
    
    # Problem Analysis
    immediateActions: Optional[str] = Field(None, alias="immediate_actions")
    problemDescription: Optional[str] = Field(None, alias="problem_description")
    whenDiscovered: Optional[str] = Field(None, alias="when_discovered")
    whereDiscovered: Optional[str] = Field(None, alias="where_discovered")
    whoDiscovered: Optional[str] = Field(None, alias="who_discovered")
    
    # Root Cause Analysis (5 Whys Method)
    problemStatement: Optional[str] = Field(None, alias="problem_statement")
    
    # Why 1
    why1: Optional[str] = None
    why1CauseCategory: Optional[str] = Field(None, alias="why1_cause_category")
    why1CauseDetails: Optional[str] = Field(None, alias="why1_cause_details")
    why1CauseDetailsOther: Optional[str] = Field(None, alias="why1_cause_details_other")
    why1StandardExists: Optional[str] = Field(None, alias="why1_standard_exists")
    why1Applied: Optional[str] = Field(None, alias="why1_applied")
    
    # Why 2
    why2: Optional[str] = None
    why2CauseCategory: Optional[str] = Field(None, alias="why2_cause_category")
    why2CauseDetails: Optional[str] = Field(None, alias="why2_cause_details")
    why2CauseDetailsOther: Optional[str] = Field(None, alias="why2_cause_details_other")
    why2StandardExists: Optional[str] = Field(None, alias="why2_standard_exists")
    why2Applied: Optional[str] = Field(None, alias="why2_applied")
    
    # Why 3
    why3: Optional[str] = None
    why3CauseCategory: Optional[str] = Field(None, alias="why3_cause_category")
    why3CauseDetails: Optional[str] = Field(None, alias="why3_cause_details")
    why3CauseDetailsOther: Optional[str] = Field(None, alias="why3_cause_details_other")
    why3StandardExists: Optional[str] = Field(None, alias="why3_standard_exists")
    why3Applied: Optional[str] = Field(None, alias="why3_applied")
    
    # Why 4
    why4: Optional[str] = None
    why4CauseCategory: Optional[str] = Field(None, alias="why4_cause_category")
    why4CauseDetails: Optional[str] = Field(None, alias="why4_cause_details")
    why4CauseDetailsOther: Optional[str] = Field(None, alias="why4_cause_details_other")
    why4StandardExists: Optional[str] = Field(None, alias="why4_standard_exists")
    why4Applied: Optional[str] = Field(None, alias="why4_applied")
    
    # Why 5
    why5: Optional[str] = None
    why5CauseCategory: Optional[str] = Field(None, alias="why5_cause_category")
    why5CauseDetails: Optional[str] = Field(None, alias="why5_cause_details")
    why5CauseDetailsOther: Optional[str] = Field(None, alias="why5_cause_details_other")
    why5StandardExists: Optional[str] = Field(None, alias="why5_standard_exists")
    why5Applied: Optional[str] = Field(None, alias="why5_applied")
    
    # Summary and Corrective Actions
    source: Optional[str] = None
    possibleCause: Optional[str] = Field(None, alias="possible_cause")
    rootCauseDescription: Optional[str] = Field(None, alias="root_cause_description")
    
    # Action Plan - Corrective Actions
    actionPlan: Optional[List[ActionPlanItem]] = Field(None, alias="action_plan")
    
    # Preventive Action Plan
    preventiveActionPlan: Optional[List[ActionPlanItem]] = Field(None, alias="preventive_action_plan")
    
    # Approval
    preparedBy: Optional[str] = Field(None, alias="prepared_by")
    capaPreparedBy: Optional[str] = Field(None, alias="capa_prepared_by")
    approvedBy: Optional[str] = Field(None, alias="approved_by")
    dateApproved: Optional[date] = Field(None, alias="date_approved")
    
    # Control Sample Photos
    controlSamplePhotos: Optional[List[str]] = Field(None, alias="control_sample_photos")

    class Config:
        populate_by_name = True

# ============================================
# RCA Response Schema (API Response)
# ============================================

class RCAResponse(BaseModel):
    id: int
    rcaNumber: str = Field(..., alias="rca_number")
    complaintId: str = Field(..., alias="complaint_id")
    dateOfReport: Optional[date] = Field(None, alias="date_of_report")
    itemCategory: Optional[str] = Field(None, alias="item_category")
    itemSubcategory: Optional[str] = Field(None, alias="item_subcategory")
    itemDescription: Optional[str] = Field(None, alias="item_description")
    summaryOfIncident: Optional[str] = Field(None, alias="summary_of_incident")
    dateOfPacking: Optional[date] = Field(None, alias="date_of_packing")
    dateOfComplaintReceive: Optional[date] = Field(None, alias="date_of_complaint_receive")
    batchCode: Optional[str] = Field(None, alias="batch_code")
    nameOfCustomer: Optional[str] = Field(None, alias="name_of_customer")
    nameOfCustomerOther: Optional[str] = Field(None, alias="name_of_customer_other")
    phoneNoOfCustomer: Optional[str] = Field(None, alias="phone_no_of_customer")
    emailOfCustomer: Optional[str] = Field(None, alias="email_of_customer")
    customerSustainInjury: Optional[str] = Field(None, alias="customer_sustain_injury")
    descriptionOfInjury: Optional[str] = Field(None, alias="description_of_injury")
    productPreparedAtCandor: Optional[str] = Field(None, alias="product_prepared_at_candor")
    otherDetailsForInvestigation: Optional[str] = Field(None, alias="other_details_for_investigation")
    problemCategory: Optional[str] = Field(None, alias="problem_category")
    severity: Optional[str] = Field(None, alias="severity")
    immediateActions: Optional[str] = Field(None, alias="immediate_actions")
    problemDescription: Optional[str] = Field(None, alias="problem_description")
    whenDiscovered: Optional[str] = Field(None, alias="when_discovered")
    whereDiscovered: Optional[str] = Field(None, alias="where_discovered")
    whoDiscovered: Optional[str] = Field(None, alias="who_discovered")
    problemStatement: Optional[str] = Field(None, alias="problem_statement")
    
    # 5 Whys
    why1: Optional[str] = None
    why1CauseCategory: Optional[str] = Field(None, alias="why1_cause_category")
    why1CauseDetails: Optional[str] = Field(None, alias="why1_cause_details")
    why1CauseDetailsOther: Optional[str] = Field(None, alias="why1_cause_details_other")
    why1StandardExists: Optional[str] = Field(None, alias="why1_standard_exists")
    why1Applied: Optional[str] = Field(None, alias="why1_applied")
    
    why2: Optional[str] = None
    why2CauseCategory: Optional[str] = Field(None, alias="why2_cause_category")
    why2CauseDetails: Optional[str] = Field(None, alias="why2_cause_details")
    why2CauseDetailsOther: Optional[str] = Field(None, alias="why2_cause_details_other")
    why2StandardExists: Optional[str] = Field(None, alias="why2_standard_exists")
    why2Applied: Optional[str] = Field(None, alias="why2_applied")
    
    why3: Optional[str] = None
    why3CauseCategory: Optional[str] = Field(None, alias="why3_cause_category")
    why3CauseDetails: Optional[str] = Field(None, alias="why3_cause_details")
    why3CauseDetailsOther: Optional[str] = Field(None, alias="why3_cause_details_other")
    why3StandardExists: Optional[str] = Field(None, alias="why3_standard_exists")
    why3Applied: Optional[str] = Field(None, alias="why3_applied")
    
    why4: Optional[str] = None
    why4CauseCategory: Optional[str] = Field(None, alias="why4_cause_category")
    why4CauseDetails: Optional[str] = Field(None, alias="why4_cause_details")
    why4CauseDetailsOther: Optional[str] = Field(None, alias="why4_cause_details_other")
    why4StandardExists: Optional[str] = Field(None, alias="why4_standard_exists")
    why4Applied: Optional[str] = Field(None, alias="why4_applied")
    
    why5: Optional[str] = None
    why5CauseCategory: Optional[str] = Field(None, alias="why5_cause_category")
    why5CauseDetails: Optional[str] = Field(None, alias="why5_cause_details")
    why5CauseDetailsOther: Optional[str] = Field(None, alias="why5_cause_details_other")
    why5StandardExists: Optional[str] = Field(None, alias="why5_standard_exists")
    why5Applied: Optional[str] = Field(None, alias="why5_applied")
    
    source: Optional[str] = None
    possibleCause: Optional[str] = Field(None, alias="possible_cause")
    rootCauseDescription: Optional[str] = Field(None, alias="root_cause_description")
    actionPlan: Optional[List[ActionPlanItem]] = Field(None, alias="action_plan")
    preventiveActionPlan: Optional[List[ActionPlanItem]] = Field(None, alias="preventive_action_plan")
    preparedBy: Optional[str] = Field(None, alias="prepared_by")
    capaPreparedBy: Optional[str] = Field(None, alias="capa_prepared_by")
    approvedBy: Optional[str] = Field(None, alias="approved_by")
    dateApproved: Optional[date] = Field(None, alias="date_approved")
    
    # Control Sample Photos
    controlSamplePhotos: Optional[str] = Field(None, alias="control_sample_photos")
    
    createdAt: Optional[str] = Field(None, alias="created_at")
    updatedAt: Optional[str] = Field(None, alias="updated_at")

    class Config:
        populate_by_name = True
        from_attributes = True

# ============================================
# RCA List Response (for pagination)
# ============================================

class RCAListResponse(BaseModel):
    data: List[RCAResponse]
    total: int
    page: int
    limit: int
    totalPages: int
