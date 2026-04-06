"""
Permission checking middleware for QA System
Provides fine-grained access control based on module_permissions table
"""

from fastapi import HTTPException, Depends, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional
import jwt

from app.core.database import get_db
from app.core.config import settings
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    """Extract user from JWT token"""
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM]
        )
        user_id = payload.get("user_id")
        email = payload.get("email")
        
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        
        return {"user_id": user_id, "email": email}
    
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired"
        )
    except jwt.JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

def check_permission(
    user_id: str,
    company_code: str,
    module_code: str,
    permission_type: str,  # 'view', 'create', 'edit', 'delete', 'approve'
    db: Session
) -> bool:
    """Check if user has specific permission for a module"""
    
    permission_column_map = {
        'view': 'can_view',
        'create': 'can_create',
        'edit': 'can_edit',
        'delete': 'can_delete',
        'approve': 'can_approve'
    }
    
    column = permission_column_map.get(permission_type)
    if not column:
        return False
    
    query = text(f"""
        SELECT {column}
        FROM module_permissions
        WHERE user_id = :user_id
        AND company_code = :company_code
        AND module_code = :module_code
        AND can_access = true
    """)
    
    result = db.execute(query, {
        "user_id": user_id,
        "company_code": company_code,
        "module_code": module_code
    }).fetchone()
    
    return result and result[0] if result else False

def require_permission(module_code: str, permission_type: str, company_code: Optional[str] = None):
    """
    Decorator to check permissions before allowing access to endpoint
    
    Args:
        module_code: Module name (complaints, rca, fishbone, license, vendor_coa, dashboard)
        permission_type: Permission type (view, create, edit, delete, approve)
        company_code: Company code (CFPL/CDPL) - if None, will check from request
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Extract dependencies
            db: Session = kwargs.get('db')
            current_user = kwargs.get('current_user')
            
            if not db or not current_user:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Missing required dependencies"
                )
            
            # Get company code from kwargs or use provided
            comp_code = company_code
            if not comp_code:
                # Try to get from request body/query params
                comp_code = kwargs.get('company') or kwargs.get('company_code') or 'CFPL'
            
            # Check permission
            has_permission = check_permission(
                user_id=current_user['user_id'],
                company_code=comp_code,
                module_code=module_code,
                permission_type=permission_type,
                db=db
            )
            
            if not has_permission:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"You don't have {permission_type} permission for {module_code}"
                )
            
            return await func(*args, **kwargs)
        
        return wrapper
    return decorator

def get_user_permissions(user_id: str, company_code: str, db: Session) -> dict:
    """Get all permissions for a user in a specific company"""
    
    query = text("""
        SELECT 
            module_code,
            can_view,
            can_create,
            can_edit,
            can_delete,
            can_approve
        FROM module_permissions
        WHERE user_id = :user_id
        AND company_code = :company_code
        AND can_access = true
    """)
    
    results = db.execute(query, {
        "user_id": user_id,
        "company_code": company_code
    }).fetchall()
    
    permissions = {}
    for row in results:
        permissions[row.module_code] = {
            'view': row.can_view,
            'create': row.can_create,
            'edit': row.can_edit,
            'delete': row.can_delete,
            'approve': row.can_approve
        }
    
    return permissions
