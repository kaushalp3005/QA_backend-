from sqlalchemy import Column, Integer, String, DateTime, Text, BigInteger, func
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class SampleVideo(Base):
    __tablename__ = "sample_videos"

    id = Column(Integer, primary_key=True, index=True)
    video_name = Column(String(255), nullable=False)
    description = Column(Text)
    category = Column(String(100))
    uploaded_by = Column(String(255))
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_url = Column(Text, nullable=False)
    file_size = Column(BigInteger)
    duration = Column(Integer)  # duration in seconds
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
