"""
QC Permissions Helper
Works with qc_users and qc_module_permissions tables
"""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text
import jwt
from app.core.config import settings

def get_qc_user_permissions(qc_user_id: int, company_code: str, db: Session) -> dict:
    """Get all permissions for a QC user in a specific company"""
    
    query = text("""
        SELECT 
            module_code,
            can_view,
            can_create,
            can_edit,
            can_delete
        FROM qc_module_permissions
        WHERE qc_user_id = :qc_user_id
        AND company_code = :company_code
        AND can_access = true
    """)
    
    results = db.execute(query, {
        "qc_user_id": qc_user_id,
        "company_code": company_code
    }).fetchall()
    
    permissions = {}
    for row in results:
        permissions[row.module_code] = {
            'view': row.can_view,
            'create': row.can_create,
            'edit': row.can_edit,
            'delete': row.can_delete
        }
    
    return permissions

def check_qc_permission(
    qc_user_id: int,
    company_code: str,
    module_code: str,
    permission_type: str,  # 'view', 'create', 'edit', 'delete'
    db: Session
) -> bool:
    """Check if QC user has specific permission for a module"""
    
    permission_column_map = {
        'view': 'can_view',
        'create': 'can_create',
        'edit': 'can_edit',
        'delete': 'can_delete'
    }
    
    column = permission_column_map.get(permission_type)
    if not column:
        return False
    
    query = text(f"""
        SELECT {column}
        FROM qc_module_permissions
        WHERE qc_user_id = :qc_user_id
        AND company_code = :company_code
        AND module_code = :module_code
        AND can_access = true
    """)
    
    result = db.execute(query, {
        "qc_user_id": qc_user_id,
        "company_code": company_code,
        "module_code": module_code
    }).fetchone()
    
    return result and result[0] if result else False
