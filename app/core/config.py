import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
import json

class Settings(BaseSettings):
    # Application Settings
    app_name: str = Field(default="Candor Foods IMS", alias="APP_NAME")
    app_version: str = Field(default="1.0.0", alias="APP_VERSION")
    ENVIRONMENT: str = Field(default="development", alias="ENVIRONMENT")
    debug: bool = Field(default=True, alias="DEBUG")
    
    # Server Configuration
    host: str = Field(default="0.0.0.0", alias="HOST")
    port: int = Field(default=8000, alias="PORT")
    reload: bool = Field(default=True, alias="RELOAD")
    
    # Database Configuration
    DB_HOST: str = Field(default="localhost", alias="DB_HOST")
    DB_PORT: int = Field(default=5432, alias="DB_PORT")
    DB_NAME: str = Field(default="test_db", alias="DB_NAME")
    DB_USER: str = Field(default="test_user", alias="DB_USER")
    DB_PASSWORD: str = Field(default="test_password", alias="DB_PASSWORD")
    database_url: str = Field(default="sqlite:///./candor_foods_ims.db", alias="DATABASE_URL")
    
    # JWT Authentication
    JWT_SECRET: str = Field(default="your-super-secret-jwt-key-change-this-in-production", alias="JWT_SECRET")
    JWT_ALGORITHM: str = Field(default="HS256", alias="JWT_ALGORITHM")
    JWT_EXPIRATION_HOURS: int = Field(default=30, alias="JWT_EXPIRATION_HOURS")
    jwt_access_token_expire_minutes: int = Field(default=30, alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES")
    jwt_refresh_token_expire_days: int = Field(default=7, alias="JWT_REFRESH_TOKEN_EXPIRE_DAYS")
    
    # Password Hashing
    bcrypt_rounds: int = Field(default=12, alias="BCRYPT_ROUNDS")
    
    # OpenFGA Configuration
    openfga_api_url: str = Field(default="http://localhost:8080", alias="OPENFGA_API_URL")
    openfga_store_id: str = Field(default="", alias="OPENFGA_STORE_ID")
    openfga_model_id: Optional[str] = Field(default=None, alias="OPENFGA_MODEL_ID")
    openfga_enabled: bool = Field(default=True, alias="OPENFGA_ENABLED")

    # AI/ML Services Configuration
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    
    # AWS S3 Configuration
    AWS_ACCESS_KEY_ID: Optional[str] = Field(default=None, alias="AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY: Optional[str] = Field(default=None, alias="AWS_SECRET_ACCESS_KEY")
    AWS_REGION: str = Field(default="ap-south-1", alias="AWS_REGION")
    AWS_S3_BUCKET_NAME: str = Field(default="complaint-module-images", alias="AWS_S3_BUCKET_NAME")
    
    # CORS Configuration
    API_CORS_ORIGINS: Optional[str] = Field(default=None, alias="API_CORS_ORIGINS")
    cors_origins: List[str] = Field(default=["http://localhost:3000", "http://127.0.0.1:3000"], alias="CORS_ORIGINS")
    cors_allow_credentials: bool = Field(default=True, alias="CORS_ALLOW_CREDENTIALS")
    
    # File Upload Configuration
    upload_dir: str = Field(default="./uploads", alias="UPLOAD_DIR")
    max_file_size: int = Field(default=10485760, alias="MAX_FILE_SIZE")  # 10MB
    allowed_extensions: List[str] = Field(default=[".jpg", ".jpeg", ".png", ".pdf", ".xlsx", ".csv"], alias="ALLOWED_EXTENSIONS")
    
    # Logging Configuration
    LOG_LEVEL: str = Field(default="INFO", alias="LOG_LEVEL")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: str = Field(default="%(asctime)s - %(name)s - %(levelname)s - %(message)s", alias="LOG_FORMAT")
    log_file: str = Field(default="./logs/app.log", alias="LOG_FILE")
    
    # Redis Configuration
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    redis_enabled: bool = Field(default=False, alias="REDIS_ENABLED")
    
    # Email Configuration
    smtp_server: str = Field(default="smtp.gmail.com", alias="SMTP_SERVER")
    smtp_port: int = Field(default=587, alias="SMTP_PORT")
    smtp_username: str = Field(default="", alias="SMTP_USERNAME")
    smtp_password: str = Field(default="", alias="SMTP_PASSWORD")
    email_from: str = Field(default="noreply@candorfoods.com", alias="EMAIL_FROM")
    email_enabled: bool = Field(default=False, alias="EMAIL_ENABLED")
    
    # SMTP Configuration (for reminder emails)
    smtp_host: Optional[str] = Field(default="smtp.gmail.com", alias="SMTP_HOST")
    smtp_user: Optional[str] = Field(default=None, alias="SMTP_USER")
    from_email: Optional[str] = Field(default=None, alias="FROM_EMAIL")
    
    # Twilio WhatsApp Configuration
    twilio_account_sid: Optional[str] = Field(default=None, alias="TWILIO_ACCOUNT_SID")
    twilio_auth_token: Optional[str] = Field(default=None, alias="TWILIO_AUTH_TOKEN")
    twilio_whatsapp_from: Optional[str] = Field(default="whatsapp:+14155238886", alias="TWILIO_WHATSAPP_FROM")
    twilio_whatsapp_to_pragati: Optional[str] = Field(default=None, alias="TWILIO_WHATSAPP_TO_PRAGATI")
    twilio_whatsapp_to_shubham: Optional[str] = Field(default=None, alias="TWILIO_WHATSAPP_TO_SHUBHAM")
    twilio_enabled: bool = Field(default=False, alias="TWILIO_ENABLED")
    
    # Company Configuration
    default_company_code: str = Field(default="CANDOR", alias="DEFAULT_COMPANY_CODE")
    default_company_name: str = Field(default="Candor Foods", alias="DEFAULT_COMPANY_NAME")
    multi_company_enabled: bool = Field(default=True, alias="MULTI_COMPANY_ENABLED")
    
    # Inventory Configuration
    qr_code_prefix: str = Field(default="CF", alias="QR_CODE_PREFIX")
    barcode_prefix: str = Field(default="880", alias="BARCODE_PREFIX")
    auto_generate_sku: bool = Field(default=True, alias="AUTO_GENERATE_SKU")
    sku_prefix: str = Field(default="CF", alias="SKU_PREFIX")
    
    # Pagination
    default_page_size: int = Field(default=20, alias="DEFAULT_PAGE_SIZE")
    max_page_size: int = Field(default=100, alias="MAX_PAGE_SIZE")
    
    # Rate Limiting
    rate_limit_enabled: bool = Field(default=True, alias="RATE_LIMIT_ENABLED")
    rate_limit_requests: int = Field(default=100, alias="RATE_LIMIT_REQUESTS")
    rate_limit_window: int = Field(default=60, alias="RATE_LIMIT_WINDOW")
    
    # Security
    secure_cookies: bool = Field(default=False, alias="SECURE_COOKIES")
    https_only: bool = Field(default=False, alias="HTTPS_ONLY")
    session_timeout: int = Field(default=3600, alias="SESSION_TIMEOUT")
    
    # Development Settings
    mock_data_enabled: bool = Field(default=True, alias="MOCK_DATA_ENABLED")
    seed_database: bool = Field(default=True, alias="SEED_DATABASE")
    auto_migrate: bool = Field(default=True, alias="AUTO_MIGRATE")
    
    @field_validator('cors_origins', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except:
                return v.split(',')
        return v
    
    @field_validator('allowed_extensions', mode='before')
    @classmethod
    def parse_allowed_extensions(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except:
                return v.split(',')
        return v
    
    @property
    def DATABASE_URL(self) -> str:
        # If DATABASE_URL env var was explicitly set to a PostgreSQL URL, use it
        if self.database_url.startswith("postgresql://") or self.database_url.startswith("postgresql+psycopg2://"):
            return self.database_url
        
        # If individual DB fields are configured (e.g. Lambda env vars), construct PostgreSQL URL
        if self.DB_HOST != "localhost" or self.DB_NAME != "test_db":
            return (
                f"postgresql+psycopg2://{self.DB_USER}:{self.DB_PASSWORD}"
                f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
            )
        
        # Fallback to default (SQLite for local development)
        return self.database_url
    
    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == "development"
    
    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"
    
    @property
    def database_echo(self) -> bool:
        return self.debug and self.is_development

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"

# Global settings instance
settings = Settings()

# OpenFGA specific configuration
class OpenFGAConfig:
    def __init__(self):
        self.api_url = settings.openfga_api_url
        self.store_id = settings.openfga_store_id
        self.model_id = settings.openfga_model_id
        self.enabled = settings.openfga_enabled
    
    @property
    def is_configured(self) -> bool:
        return bool(self.api_url and self.store_id)
    
    def validate_configuration(self):
        if self.enabled and not self.is_configured:
            raise ValueError(
                "OpenFGA is enabled but not properly configured. "
                "Please set OPENFGA_API_URL and OPENFGA_STORE_ID in environment variables."
            )

openfga_config = OpenFGAConfig()