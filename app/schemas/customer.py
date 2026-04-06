from pydantic import BaseModel, Field
from typing import Optional

class CustomerOption(BaseModel):
    """Single customer option for dropdown"""
    id: int
    customer_name: str

class CustomerMeta(BaseModel):
    """Metadata for customer dropdown response"""
    total_customers: int
    limit: int
    offset: int
    search: Optional[str] = None

class CustomerDropdownQuery(BaseModel):
    """Query parameters for customer dropdown"""
    search: Optional[str] = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)

class CustomerDropdownResponse(BaseModel):
    """Response model for customer dropdown"""
    customers: list[CustomerOption]
    meta: dict
