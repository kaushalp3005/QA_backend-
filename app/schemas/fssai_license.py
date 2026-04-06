from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date

class LicenseBase(BaseModel):
    company_name: str = Field(..., min_length=1)
    location: str = Field(..., min_length=1)
    license_no: str = Field(..., min_length=1)
    validity: str = Field(..., min_length=1)
    type: str = Field(..., pattern="^(Central|State)$")
    status: Optional[str] = Field(default="Active", pattern="^(Active|Surrender)$")
    business_types: Optional[List[str]] = Field(default_factory=list)
    issuing_authority: Optional[str] = None
    remind_me_in: Optional[str] = None  # "5 days", "15 days", "30 days", "2 months"

class LicenseCreate(LicenseBase):
    pass

class LicenseUpdate(BaseModel):
    company_name: Optional[str] = None
    location: Optional[str] = None
    validity: Optional[str] = None
    type: Optional[str] = Field(None, pattern="^(Central|State)$")
    status: Optional[str] = Field(None, pattern="^(Active|Surrender)$")
    business_types: Optional[List[str]] = None
    issuing_authority: Optional[str] = None
    remind_me_in: Optional[str] = None

class LicenseResponse(LicenseBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class LicenseListResponse(BaseModel):
    total: int
    licenses: List[LicenseResponse]

class LicenseStatsResponse(BaseModel):
    total_licenses: int
    central_licenses: int
    state_licenses: int
    active_licenses: int
    surrendered_licenses: int
