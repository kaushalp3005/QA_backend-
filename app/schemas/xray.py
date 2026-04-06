"""
Pydantic schemas for X-Ray Detection API
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class XRayRecordCreate(BaseModel):
    """Schema for creating X-Ray record"""
    date: str = Field(..., description="Check date (YYYY-MM-DD)")
    time: str = Field(..., description="Check time (HH:MM)")
    product_name: str = Field(..., min_length=1, max_length=255, description="Product name")
    batch_no: str = Field(..., min_length=1, max_length=100, description="Batch number")
    ss316: bool = Field(default=False, description="SS 316 sensitivity check")
    ceramic: bool = Field(default=False, description="Ceramic sensitivity check")
    soda_lime_glass: bool = Field(default=False, description="Soda lime glass check")
    action_on_xray: Optional[str] = Field(None, max_length=500, description="Corrective action on X-Ray")
    action_on_product_passed: Optional[str] = Field(None, max_length=500, description="Corrective action on product")
    calibrated_monitored_by: Optional[str] = Field(None, max_length=255, description="Calibration technician name")
    verified_by: Optional[str] = Field(None, max_length=255, description="Verification person name")
    remarks: Optional[str] = Field(None, max_length=2000, description="Additional remarks")


class XRayRecordUpdate(BaseModel):
    """Schema for updating X-Ray record (all fields optional)"""
    date: Optional[str] = None
    time: Optional[str] = None
    product_name: Optional[str] = Field(None, max_length=255)
    batch_no: Optional[str] = Field(None, max_length=100)
    ss316: Optional[bool] = None
    ceramic: Optional[bool] = None
    soda_lime_glass: Optional[bool] = None
    action_on_xray: Optional[str] = Field(None, max_length=500)
    action_on_product_passed: Optional[str] = Field(None, max_length=500)
    calibrated_monitored_by: Optional[str] = Field(None, max_length=255)
    verified_by: Optional[str] = Field(None, max_length=255)
    remarks: Optional[str] = Field(None, max_length=2000)


class XRayRecordResponse(BaseModel):
    """Schema for X-Ray record response"""
    id: int
    date: str
    time: str
    product_name: str
    batch_no: str
    ss316: bool
    ceramic: bool
    soda_lime_glass: bool
    action_on_xray: Optional[str]
    action_on_product_passed: Optional[str]
    calibrated_monitored_by: Optional[str]
    verified_by: Optional[str]
    remarks: Optional[str]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class XRayRecordListResponse(BaseModel):
    """Schema for paginated X-Ray records list"""
    total: int
    skip: int
    limit: int
    records: list[XRayRecordResponse]


class XRayRecordDateResponse(BaseModel):
    """Schema for X-Ray records by date"""
    date: str
    count: int
    records: list[XRayRecordResponse]
