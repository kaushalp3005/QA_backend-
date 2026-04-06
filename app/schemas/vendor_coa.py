from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class VendorCOABase(BaseModel):
    vendor_name: str
    lot_batch_number: str
    item_name: str
    item_subcategory: str
    item_type: Optional[str] = None
    date: str
    file_name: str
    file_type: str
    file_url: str

class VendorCOACreate(BaseModel):
    vendor_name: str
    lot_batch_number: str
    item_name: str
    item_subcategory: str
    item_type: Optional[str] = None
    date: str

class VendorCOAResponse(VendorCOABase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class VendorCOAListResponse(BaseModel):
    records: list[VendorCOAResponse]
    total: int
    page: int = 1
    page_size: int = 100
