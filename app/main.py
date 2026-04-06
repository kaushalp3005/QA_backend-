from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.routers import auth, permissions, dropdown, alerts_recipients, sku, license, vendor_coa
from app.routers import complaints, rca, fishbone, metal_detector, xray
import traceback

app = FastAPI(
    title="QA Complaint Management API", 
    version="1.0.0"
    # No root_path needed for $default stage
)

# CORS Configuration
def is_allowed_origin(origin: str) -> bool:
    """Check if origin is allowed, including Netlify preview deployments"""
    allowed_patterns = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:4000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
        "http://127.0.0.1:4000",
        "https://qa-system.netlify.app",
    ]
    
    # Add origins from environment variable
    if settings.API_CORS_ORIGINS and settings.API_CORS_ORIGINS.strip() != "*":
        additional_origins = [o.strip() for o in settings.API_CORS_ORIGINS.split(",") if o.strip()]
        allowed_patterns.extend(additional_origins)
    
    # Check exact matches
    if origin in allowed_patterns:
        return True
    
    # Check Netlify preview deployments (pattern: https://qa-system--*.netlify.app)
    if origin.startswith("https://qa-system--") and origin.endswith(".netlify.app"):
        return True
    
    return False

if settings.API_CORS_ORIGINS and settings.API_CORS_ORIGINS.strip() == "*":
    # Allow all origins (credentials must be False)
    origins = ["*"]
    allow_credentials = False
else:
    # Specific origins (credentials can be True)
    origins = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:4000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
        "http://127.0.0.1:4000",
        "https://qa-system.netlify.app",
    ]
    
    if settings.API_CORS_ORIGINS:
        additional_origins = [o.strip() for o in settings.API_CORS_ORIGINS.split(",") if o.strip()]
        origins.extend(additional_origins)
    
    allow_credentials = True

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https://qa-system--.*\.netlify\.app" if not (settings.API_CORS_ORIGINS and settings.API_CORS_ORIGINS.strip() == "*") else None,
    allow_origins=origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

@app.options("/{full_path:path}")
async def options_handler():
    """Handle all OPTIONS requests for CORS preflight"""
    return {}

# Global exception handlers to ensure CORS headers are always sent
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions with CORS headers"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers={
            "Access-Control-Allow-Origin": request.headers.get("origin", "*"),
            "Access-Control-Allow-Credentials": "true",
            "Access-Control-Allow-Methods": "*",
            "Access-Control-Allow-Headers": "*",
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors with CORS headers"""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors(), "body": exc.body},
        headers={
            "Access-Control-Allow-Origin": request.headers.get("origin", "*"),
            "Access-Control-Allow-Credentials": "true",
            "Access-Control-Allow-Methods": "*",
            "Access-Control-Allow-Headers": "*",
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle all other exceptions with CORS headers"""
    import logging
    logger = logging.getLogger(__name__)
    logger.error(f"Unhandled exception: {str(exc)}")
    logger.error(traceback.format_exc())
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": f"Internal server error: {str(exc)}"},
        headers={
            "Access-Control-Allow-Origin": request.headers.get("origin", "*"),
            "Access-Control-Allow-Credentials": "true",
            "Access-Control-Allow-Methods": "*",
            "Access-Control-Allow-Headers": "*",
        }
    )

@app.get("/health")
def health_check():
    return {"status": "ok", "message": "QA Complaint Management API is running"}

@app.get("/debug-config")
def debug_config():
    """Debug endpoint to check environment configuration"""
    import os
    import boto3
    from botocore.exceptions import ClientError
    
    s3_test = "NOT_TESTED"
    try:
        s3_client = boto3.client('s3', region_name=os.getenv("AWS_REGION", "ap-south-1"))
        bucket = os.getenv("AWS_S3_BUCKET_NAME", "complaint-module-images")
        s3_client.list_objects_v2(Bucket=bucket, MaxKeys=1)
        s3_test = "SUCCESS - S3 accessible"
    except ClientError as e:
        s3_test = f"FAILED - {e.response['Error']['Code']}: {e.response['Error']['Message']}"
    except Exception as e:
        s3_test = f"ERROR - {str(e)}"
    
    return {
        "s3_bucket": os.getenv("AWS_S3_BUCKET_NAME", "NOT_SET"),
        "aws_region": os.getenv("AWS_REGION", "NOT_SET"),
        "has_access_key": "YES" if os.getenv("AWS_ACCESS_KEY_ID") else "NO",
        "cors_origins": os.getenv("API_CORS_ORIGINS", "NOT_SET"),
        "db_host": os.getenv("DB_HOST", "NOT_SET")[:20] + "..." if os.getenv("DB_HOST") else "NOT_SET",
        "s3_test": s3_test
    }

# Include QA Module routers
app.include_router(auth.router)
app.include_router(permissions.router)
app.include_router(dropdown.router)
app.include_router(alerts_recipients.router)
app.include_router(sku.router)
app.include_router(license.router)
app.include_router(vendor_coa.router)
app.include_router(complaints.router)
app.include_router(rca.router)
app.include_router(fishbone.router)
app.include_router(metal_detector.router)
app.include_router(xray.router)

# Only run uvicorn when executed directly (not in Lambda)
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)