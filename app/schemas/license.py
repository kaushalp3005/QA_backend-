from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Any


class LicenseBase(BaseModel):
    company_name: str = Field(..., description="Company name")
    location: str = Field(..., description="Location")
    license_no: str = Field(..., description="License number")
    validity: str = Field(..., description="License validity date")
    type: str = Field(..., description="License type (Central or State)")
    status: Optional[str] = Field(default="Active", description="License status")
    business_types: Optional[List[str]] = Field(default=[], description="Business types")
    issuing_authority: Optional[str] = Field(None, description="Issuing authority")
    remind_me_in: Optional[str] = Field(None, description="Reminder duration")


class LicenseCreate(LicenseBase):
    pass


class LicenseUpdate(BaseModel):
    company_name: Optional[str] = None
    location: Optional[str] = None
    license_no: Optional[str] = None
    validity: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    business_types: Optional[List[str]] = None
    issuing_authority: Optional[str] = None
    remind_me_in: Optional[str] = None


class LicenseResponse(LicenseBase):
    id: int
    # Reminder tracking fields
    last_reminder_sent: Optional[datetime] = None
    reminder_ignored: Optional[bool] = None
    reminder_ignored_at: Optional[datetime] = None
    reminders_sent_count: Optional[int] = None
    final_reminder_days: Optional[Any] = None
    # Timestamps
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class LicenseListResponse(BaseModel):
    licenses: list[LicenseResponse]
    total: int
    page: int
    limit: int
