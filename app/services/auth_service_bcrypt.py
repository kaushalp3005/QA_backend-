"""
Authentication service using bcrypt for password hashing
"""

import bcrypt
from datetime import datetime, timedelta
from typing import Optional, Dict
import jwt
from sqlalchemy import text
from app.core.database import get_db

# JWT Configuration
SECRET_KEY = "your-secret-key-here-change-in-production"  # Change this in production!
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

class AuthService:
    """Authentication service for user login and password management"""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using bcrypt"""
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        try:
            return bcrypt.checkpw(
                plain_password.encode('utf-8'),
                hashed_password.encode('utf-8')
            )
        except Exception:
            return False
    
    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt
    
    @staticmethod
    def verify_token(token: str) -> Optional[Dict]:
        """Verify JWT token and return payload"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.JWTError:
            return None
    
    @staticmethod
    async def authenticate_user(email: str, password: str, company: str):
        """Authenticate user with email and password - qc_users table for both companies"""
        db = next(get_db())
        
        try:
            # Get user from database
            query = text("""
                SELECT id, email, password_hash, created_at, last_login
                FROM qc_users
                WHERE email = :email
            """)
            
            result = db.execute(query, {"email": email})
            user = result.fetchone()
            
            if not user:
                return None
            
            # Verify password
            if not AuthService.verify_password(password, user.password_hash):
                return None
            
            # Update last login
            update_query = text("""
                UPDATE qc_users
                SET last_login = CURRENT_TIMESTAMP
                WHERE id = :user_id
            """)
            db.execute(update_query, {"user_id": user.id})
            db.commit()
            
            # Return user data (excluding password_hash)
            return {
                "id": user.id,
                "email": user.email,
                "created_at": user.created_at,
                "last_login": datetime.utcnow()
            }
            
        except Exception as e:
            print(f"Authentication error: {e}")
            return None
        finally:
            db.close()
    
    @staticmethod
    async def change_password(user_id: int, current_password: str, new_password: str, company: str) -> bool:
        """Change user password - qc_users table"""
        db = next(get_db())
        
        try:
            # Get current password hash
            query = text("""
                SELECT password_hash
                FROM qc_users
                WHERE id = :user_id
            """)
            
            result = db.execute(query, {"user_id": user_id})
            user = result.fetchone()
            
            if not user:
                return False
            
            # Verify current password
            if not AuthService.verify_password(current_password, user.password_hash):
                return False
            
            # Hash new password
            new_hash = AuthService.hash_password(new_password)
            
            # Update password
            update_query = text("""
                UPDATE qc_users
                SET password_hash = :new_hash,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = :user_id
            """)
            
            db.execute(update_query, {"new_hash": new_hash, "user_id": user_id})
            db.commit()
            
            return True
            
        except Exception as e:
            print(f"Change password error: {e}")
            return False
        finally:
            db.close()
