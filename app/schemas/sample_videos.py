from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List

class SampleVideoBase(BaseModel):
    video_name: str = Field(..., description="Name of the video")
    description: Optional[str] = Field(None, description="Video description")
    category: Optional[str] = Field(None, description="Video category")
    uploaded_by: Optional[str] = Field(None, description="Name of the person who uploaded")

class SampleVideoCreate(SampleVideoBase):
    pass

class SampleVideoResponse(SampleVideoBase):
    id: int
    file_name: str
    file_type: str
    file_url: str
    file_size: Optional[int]
    duration: Optional[int]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class SampleVideoListResponse(BaseModel):
    total: int
    videos: List[SampleVideoResponse]
    page: int
    limit: int
