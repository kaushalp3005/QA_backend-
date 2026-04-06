"""
AWS S3 Service
Handles file uploads and management for complaint images
"""

import boto3
from botocore.exceptions import ClientError
from typing import Optional, BinaryIO
import os
from datetime import datetime
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

class S3Service:
    """Service for managing files in AWS S3"""
    
    def __init__(self):
        """Initialize S3 client with credentials from environment or IAM role"""
        self.last_error: Optional[str] = None
        # Prefer IAM role when running in AWS Lambda; ignore any env access keys there
        is_lambda = bool(os.getenv("AWS_LAMBDA_FUNCTION_NAME") or os.getenv("AWS_EXECUTION_ENV"))

        if is_lambda:
            logger.info("Initializing S3 client with IAM role (Lambda runtime); ignoring env access keys")
            self.s3_client = boto3.client('s3', region_name=settings.AWS_REGION)
        elif settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
            logger.info("Initializing S3 client with explicit access key credentials from environment")
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION
            )
        else:
            logger.info("Initializing S3 client using default credential chain (no explicit keys)")
            self.s3_client = boto3.client('s3', region_name=settings.AWS_REGION)
        self.bucket_name = settings.AWS_S3_BUCKET_NAME
        logger.info(f"📦 S3 Service initialized: bucket={self.bucket_name}, region={settings.AWS_REGION}")
    
    def upload_file(
        self, 
        file_obj: BinaryIO, 
        file_name: str, 
        folder: str = "complaints",
        content_type: str = "image/jpeg"
    ) -> Optional[str]:
        """
        Upload a file to S3 bucket
        
        Args:
            file_obj: File object to upload
            file_name: Name of the file
            folder: Folder path in S3 (default: complaints)
            content_type: MIME type of the file
            
        Returns:
            Public URL of uploaded file or None if failed
        """
        try:
            # reset last error
            self.last_error = None
            logger.info(f"Starting S3 upload: file={file_name}, folder={folder}, content_type={content_type}")
            logger.info(f"S3 bucket: {self.bucket_name}, region: {settings.AWS_REGION}")
            
            # Generate unique file name with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            file_extension = os.path.splitext(file_name)[1]
            unique_filename = f"{os.path.splitext(file_name)[0]}_{timestamp}{file_extension}"
            
            # S3 key (path)
            s3_key = f"{folder}/{unique_filename}"
            logger.info(f"Generated S3 key: {s3_key}")
            
            # Upload to S3
            logger.info(f"Uploading to S3...")
            self.s3_client.upload_fileobj(
                file_obj,
                self.bucket_name,
                s3_key,
                ExtraArgs={
                    'ContentType': content_type
                    # ACL removed - bucket is already public via bucket policy
                }
            )
            
            # Generate public URL
            file_url = f"https://{self.bucket_name}.s3.{settings.AWS_REGION}.amazonaws.com/{s3_key}"
            
            logger.info(f"✅ File uploaded successfully: {s3_key}")
            logger.info(f"✅ Public URL: {file_url}")
            return file_url
            
        except ClientError as e:
            code = e.response.get('Error', {}).get('Code', 'Unknown')
            msg = e.response.get('Error', {}).get('Message', 'Unknown')
            self.last_error = f"{code}: {msg}"
            logger.error(f"ClientError uploading file to S3: {self.last_error}")
            return None
        except Exception as e:
            self.last_error = str(e)
            logger.error(f"Unexpected error uploading file: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def upload_multiple_files(
        self,
        files: list,
        folder: str = "complaints"
    ) -> list[str]:
        """
        Upload multiple files to S3
        
        Args:
            files: List of file objects
            folder: Folder path in S3
            
        Returns:
            List of public URLs
        """
        logger.info(f"Starting batch upload: {len(files)} files to folder '{folder}'")
        urls = []
        for idx, file in enumerate(files, 1):
            logger.info(f"Processing file {idx}/{len(files)}: {file.filename}")
            # Determine content type from file extension
            file_extension = os.path.splitext(file.filename)[1].lower()
            content_type_mapping = {
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.png': 'image/png',
                '.gif': 'image/gif',
                '.pdf': 'application/pdf',
                '.webp': 'image/webp'
            }
            content_type = content_type_mapping.get(file_extension, 'application/octet-stream')
            
            url = self.upload_file(
                file.file,
                file.filename,
                folder=folder,
                content_type=content_type
            )
            if url:
                urls.append(url)
                logger.info(f"✅ File {idx}/{len(files)} uploaded successfully")
            else:
                logger.error(f"File {idx}/{len(files)} upload failed: {file.filename}. Last error: {self.last_error}")

        logger.info(f"Batch upload complete: {len(urls)}/{len(files)} successful")
        return urls
    
    def delete_file(self, file_url: str) -> bool:
        """
        Delete a file from S3 bucket
        
        Args:
            file_url: Public URL of the file to delete
            
        Returns:
            True if deleted successfully, False otherwise
        """
        try:
            # Extract S3 key from URL
            # URL format: https://bucket-name.s3.region.amazonaws.com/folder/filename
            s3_key = file_url.split(f"{self.bucket_name}.s3.{settings.AWS_REGION}.amazonaws.com/")[1]
            
            # Delete from S3
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            
            logger.info(f"File deleted successfully: {s3_key}")
            return True
            
        except ClientError as e:
            code = e.response.get('Error', {}).get('Code', 'Unknown')
            msg = e.response.get('Error', {}).get('Message', 'Unknown')
            self.last_error = f"{code}: {msg}"
            logger.error(f"Error deleting file from S3: {self.last_error}")
            return False
        except Exception as e:
            self.last_error = str(e)
            logger.error(f"Unexpected error deleting file: {e}")
            return False
    
    def delete_multiple_files(self, file_urls: list[str]) -> int:
        """
        Delete multiple files from S3
        
        Args:
            file_urls: List of public URLs to delete
            
        Returns:
            Number of files deleted successfully
        """
        deleted_count = 0
        for url in file_urls:
            if self.delete_file(url):
                deleted_count += 1
        return deleted_count
    
    def get_file_url(self, s3_key: str) -> str:
        """
        Generate public URL for a file in S3
        
        Args:
            s3_key: S3 key (path) of the file
            
        Returns:
            Public URL of the file
        """
        return f"https://{self.bucket_name}.s3.{settings.AWS_REGION}.amazonaws.com/{s3_key}"
    
    def check_file_exists(self, file_url: str) -> bool:
        """
        Check if a file exists in S3
        
        Args:
            file_url: Public URL of the file
            
        Returns:
            True if file exists, False otherwise
        """
        try:
            s3_key = file_url.split(f"{self.bucket_name}.s3.{settings.AWS_REGION}.amazonaws.com/")[1]
            self.s3_client.head_object(Bucket=self.bucket_name, Key=s3_key)
            return True
        except ClientError:
            return False


# Singleton instance
s3_service = S3Service()
