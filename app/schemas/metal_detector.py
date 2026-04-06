from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class MDEntryCreate(BaseModel):
    date: str
    time: str
    identificationNo: str
    location: Optional[str] = None
    machineDetails: Optional[str] = None
    customerName: Optional[str] = None
    productName: Optional[str] = None
    batchLotNo: Optional[str] = None
    sensitivityFE: Optional[str] = None
    sensitivityFEChecked: bool = False
    sensitivityNFE: Optional[str] = None
    sensitivityNFEChecked: bool = False
    sensitivitySS: Optional[str] = None
    sensitivitySSChecked: bool = False
    correctiveActionOnDetector: Optional[str] = None
    correctiveActionOnProduct: Optional[str] = None
    calibratedBy: str
    verifiedBy: str
    remarks: Optional[str] = None


class MDSummaryRecord(BaseModel):
    entry_date: str
    entry_time: str
    identification_no: str
    location: Optional[str] = None
    customer_name: Optional[str] = None
    batch_lot_no: Optional[str] = None
    calibrated_by: str
    verified_by: str
    status: Optional[str] = None
    remarks: Optional[str] = None


class MDCreateRequest(BaseModel):
    baseId: str
    summaryRecord: MDSummaryRecord
    entries: List[MDEntryCreate]


class MDEntryResponse(BaseModel):
    id: int
    record_id: int
    entry_date: str
    entry_time: str
    identification_no: str
    location: Optional[str] = None
    machine_details: Optional[str] = None
    customer_name: Optional[str] = None
    product_name: Optional[str] = None
    batch_lot_no: Optional[str] = None
    sensitivity_fe: Optional[str] = None
    sensitivity_fe_checked: bool = False
    sensitivity_nfe: Optional[str] = None
    sensitivity_nfe_checked: bool = False
    sensitivity_ss: Optional[str] = None
    sensitivity_ss_checked: bool = False
    corrective_action_on_detector: Optional[str] = None
    corrective_action_on_product: Optional[str] = None
    calibrated_by: str
    verified_by: str
    remarks: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MDRecordResponse(BaseModel):
    id: int
    batch_id: str
    entry_date: str
    entry_time: str
    identification_no: str
    location: Optional[str] = None
    customer_name: Optional[str] = None
    batch_lot_no: Optional[str] = None
    calibrated_by: str
    verified_by: str
    status: Optional[str] = None
    remarks: Optional[str] = None
    entry_count: int = 1
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MDRecordWithEntriesResponse(MDRecordResponse):
    entries: List[MDEntryResponse] = []


class MDRecordListResponse(BaseModel):
    records: List[MDRecordResponse]
    total: int


class MDSingleEntryRequest(BaseModel):
    """Request to save a single entry. Creates parent record if record_id is None."""
    record_id: Optional[int] = None
    entry: MDEntryCreate


class MDEntryUpdate(BaseModel):
    entry_date: Optional[str] = None
    entry_time: Optional[str] = None
    identification_no: Optional[str] = None
    customer_name: Optional[str] = None
    product_name: Optional[str] = None
    batch_lot_no: Optional[str] = None
    sensitivity_fe_checked: Optional[bool] = None
    sensitivity_nfe_checked: Optional[bool] = None
    sensitivity_ss_checked: Optional[bool] = None
    corrective_action_on_detector: Optional[str] = None
    corrective_action_on_product: Optional[str] = None
    calibrated_by: Optional[str] = None
    verified_by: Optional[str] = None
    remarks: Optional[str] = None


class MDRecordUpdate(BaseModel):
    entry_date: Optional[str] = None
    entry_time: Optional[str] = None
    identification_no: Optional[str] = None
    customer_name: Optional[str] = None
    batch_lot_no: Optional[str] = None
    calibrated_by: Optional[str] = None
    verified_by: Optional[str] = None
    status: Optional[str] = None
    remarks: Optional[str] = None
    entries: Optional[List[MDEntryUpdate]] = None
