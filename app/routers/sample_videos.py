from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from sqlalchemy import text, or_
from typing import Optional
import boto3
from botocore.exceptions import ClientError
import uuid
from datetime import datetime

from app.core.database import get_db
from app.core.config import settings
from app.schemas.sample_videos import SampleVideoResponse, SampleVideoListResponse

router = APIRouter(prefix="/sample-videos", tags=["Sample Videos"])

# S3 Configuration from settings
s3_client = None
try:
    if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY and settings.AWS_S3_BUCKET_NAME:
        s3_client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION or 'ap-south-1'
        )
        print(f"S3 configured successfully for bucket: {settings.AWS_S3_BUCKET_NAME}")
    else:
        print("WARNING: S3 credentials not fully configured. Video uploads will fail.")
except Exception as e:
    print(f"ERROR configuring S3: {str(e)}")

def get_table_name(company: str) -> str:
    """Get the appropriate table name based on company"""
    company_upper = company.upper()
    if company_upper not in ["CDPL", "CFPL"]:
        raise HTTPException(status_code=400, detail="Invalid company. Must be CDPL or CFPL")
    return f"sample_videos_{company_upper.lower()}"

def upload_file_to_s3(file: UploadFile, company: str) -> dict:
    """Upload file to S3 and return the URL"""
    if not s3_client:
        raise HTTPException(status_code=500, detail="S3 is not configured. Please set AWS credentials in .env file.")
    
    if not settings.AWS_S3_BUCKET_NAME:
        raise HTTPException(status_code=500, detail="S3 bucket name is not configured")
    
    # Validate file type (video files only)
    allowed_types = ['video/mp4', 'video/mpeg', 'video/quicktime', 'video/x-msvideo', 'video/webm']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail=f"Invalid file type. Only video files are allowed (MP4, MOV, AVI, WEBM)")
    
    # Validate file size (max 100MB for videos)
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    max_size = 100 * 1024 * 1024  # 100MB
    if file_size > max_size:
        raise HTTPException(status_code=400, detail=f"File size too large. Maximum size is 100MB")
    
    # Generate unique filename with company prefix
    file_extension = file.filename.split('.')[-1] if '.' in file.filename else 'mp4'
    unique_filename = f"{uuid.uuid4()}.{file_extension}"
    # S3 folder structure: sample-records/CDPL/ or sample-records/CFPL/
    s3_key = f"sample-records/{company.upper()}/{unique_filename}"
    
    try:
        # Upload to S3
        s3_client.upload_fileobj(
            file.file,
            settings.AWS_S3_BUCKET_NAME,
            s3_key,
            ExtraArgs={'ContentType': file.content_type}
        )
        
        # Generate S3 URL
        file_url = f"https://{settings.AWS_S3_BUCKET_NAME}.s3.{settings.AWS_REGION or 'ap-south-1'}.amazonaws.com/{s3_key}"
        
        return {
            "file_name": unique_filename,
            "file_type": file.content_type,
            "file_url": file_url,
            "file_size": file_size
        }
    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload file to S3: {str(e)}")

@router.post("/", response_model=SampleVideoResponse)
async def upload_sample_video(
    company: str = Form(..., description="Company name (CDPL or CFPL)"),
    video_name: str = Form(...),
    description: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    uploaded_by: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload a sample video to S3 and save metadata to database"""
    
    # Get table name based on company
    table_name = get_table_name(company)
    
    # Upload file to S3
    upload_result = upload_file_to_s3(file, company)
    
    # Insert into database
    insert_query = text(f"""
        INSERT INTO {table_name} 
        (video_name, description, category, uploaded_by, file_name, file_type, file_url, file_size, created_at, updated_at)
        VALUES 
        (:video_name, :description, :category, :uploaded_by, :file_name, :file_type, :file_url, :file_size, NOW(), NOW())
        RETURNING id, video_name, description, category, uploaded_by, file_name, file_type, file_url, file_size, duration, created_at, updated_at
    """)
    
    result = db.execute(insert_query, {
        "video_name": video_name,
        "description": description,
        "category": category,
        "uploaded_by": uploaded_by,
        "file_name": upload_result["file_name"],
        "file_type": upload_result["file_type"],
        "file_url": upload_result["file_url"],
        "file_size": upload_result["file_size"]
    })
    
    db.commit()
    
    row = result.fetchone()
    return SampleVideoResponse(
        id=row[0],
        video_name=row[1],
        description=row[2],
        category=row[3],
        uploaded_by=row[4],
        file_name=row[5],
        file_type=row[6],
        file_url=row[7],
        file_size=row[8],
        duration=row[9],
        created_at=row[10],
        updated_at=row[11]
    )

@router.get("/", response_model=SampleVideoListResponse)
def get_sample_videos(
    company: str = Query(..., description="Company name (CDPL or CFPL)"),
    page: int = 1,
    limit: int = 10,
    search: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get all sample videos with pagination and search"""
    
    # Get table name based on company
    table_name = get_table_name(company)
    
    offset = (page - 1) * limit
    
    # Build WHERE clause
    where_conditions = []
    params = {"limit": limit, "offset": offset}
    
    if search:
        where_conditions.append("""
            (video_name ILIKE :search 
            OR description ILIKE :search 
            OR uploaded_by ILIKE :search)
        """)
        params["search"] = f"%{search}%"
    
    if category:
        where_conditions.append("category = :category")
        params["category"] = category
    
    where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
    
    # Get total count
    count_query = text(f"SELECT COUNT(*) FROM {table_name} WHERE {where_clause}")
    count_result = db.execute(count_query, {k: v for k, v in params.items() if k not in ['limit', 'offset']})
    total = count_result.scalar()
    
    # Get paginated results
    select_query = text(f"""
        SELECT id, video_name, description, category, uploaded_by, file_name, file_type, file_url, file_size, duration, created_at, updated_at
        FROM {table_name}
        WHERE {where_clause}
        ORDER BY created_at DESC
        LIMIT :limit OFFSET :offset
    """)
    
    result = db.execute(select_query, params)
    rows = result.fetchall()
    
    videos = [
        SampleVideoResponse(
            id=row[0],
            video_name=row[1],
            description=row[2],
            category=row[3],
            uploaded_by=row[4],
            file_name=row[5],
            file_type=row[6],
            file_url=row[7],
            file_size=row[8],
            duration=row[9],
            created_at=row[10],
            updated_at=row[11]
        )
        for row in rows
    ]
    
    return SampleVideoListResponse(
        total=total,
        videos=videos,
        page=page,
        limit=limit
    )

@router.get("/{video_id}", response_model=SampleVideoResponse)
def get_sample_video(
    video_id: int,
    company: str = Query(..., description="Company name (CDPL or CFPL)"),
    db: Session = Depends(get_db)
):
    """Get a single sample video by ID"""
    
    # Get table name based on company
    table_name = get_table_name(company)
    
    query = text(f"""
        SELECT id, video_name, description, category, uploaded_by, file_name, file_type, file_url, file_size, duration, created_at, updated_at
        FROM {table_name}
        WHERE id = :video_id
    """)
    
    result = db.execute(query, {"video_id": video_id})
    row = result.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="Video not found")
    
    return SampleVideoResponse(
        id=row[0],
        video_name=row[1],
        description=row[2],
        category=row[3],
        uploaded_by=row[4],
        file_name=row[5],
        file_type=row[6],
        file_url=row[7],
        file_size=row[8],
        duration=row[9],
        created_at=row[10],
        updated_at=row[11]
    )

@router.delete("/{video_id}")
def delete_sample_video(
    video_id: int,
    company: str = Query(..., description="Company name (CDPL or CFPL)"),
    db: Session = Depends(get_db)
):
    """Delete a sample video"""
    
    # Get table name based on company
    table_name = get_table_name(company)
    
    # Get video details first
    select_query = text(f"SELECT file_url FROM {table_name} WHERE id = :video_id")
    result = db.execute(select_query, {"video_id": video_id})
    row = result.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="Video not found")
    
    # Delete from database
    delete_query = text(f"DELETE FROM {table_name} WHERE id = :video_id")
    db.execute(delete_query, {"video_id": video_id})
    db.commit()
    
    # Note: Optionally delete from S3 as well
    # You can implement S3 deletion here if needed
    
    return {"message": "Video deleted successfully"}
