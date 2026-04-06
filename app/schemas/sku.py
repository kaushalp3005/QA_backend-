from pydantic import BaseModel
from typing import Optional

class SkuDropdownOptions(BaseModel):
    """Available SKU dropdown options"""
    item_categories: list[str] = []
    sub_categories: list[str] = []
    item_descriptions: list[str] = []

class SkuDropdownResponse(BaseModel):
    """Response model for SKU dropdown"""
    options: SkuDropdownOptions
