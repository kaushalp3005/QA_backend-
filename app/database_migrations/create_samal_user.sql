-- SQL Script to create user for Samal Kumar
-- Email: samal.kumar@candorfoods.in
-- Password: samalkumar
-- Provides access to INWARD and OUTWARD modules with view, create, edit, and approve permissions

-- Note: The password_hash needs to be generated using bcrypt
-- To generate password hash, run:
-- python -c "import bcrypt; print(bcrypt.hashpw('samalkumar'.encode(), bcrypt.gensalt()).decode())"

-- Step 1: Create user in users table
-- Replace 'GENERATED_USER_ID' and 'GENERATED_PASSWORD_HASH' with actual values

/*
INSERT INTO users (
    id, 
    email, 
    name, 
    password_hash, 
    is_developer, 
    is_active,
    created_at,
    updated_at
) VALUES (
    'GENERATED_USER_ID'::uuid,
    'samal.kumar@candorfoods.in',
    'Samal Kumar',
    'GENERATED_PASSWORD_HASH',
    false,
    true,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
);
*/

-- Step 2: Add user to company roles for CFPL
/*
INSERT INTO user_company_roles (
    user_id, 
    company_code, 
    role,
    created_at,
    updated_at
) VALUES (
    'GENERATED_USER_ID'::uuid,
    'CFPL',
    'ops',
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
);
*/

-- Step 2b: Add user to company roles for CDPL
/*
INSERT INTO user_company_roles (
    user_id, 
    company_code, 
    role,
    created_at,
    updated_at
) VALUES (
    'GENERATED_USER_ID'::uuid,
    'CDPL',
    'ops',
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
);
*/

-- Step 3: Add INWARD module permissions for CFPL
/*
INSERT INTO module_permissions (
    user_id,
    company_code,
    module_code,
    can_access,
    can_view,
    can_create,
    can_edit,
    can_delete,
    can_approve,
    created_at,
    updated_at
) VALUES (
    'GENERATED_USER_ID'::uuid,
    'CFPL',
    'INWARD',
    true,
    true,
    true,
    true,
    false,
    true,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
);
*/

-- Step 4: Add OUTWARD module permissions for CFPL
/*
INSERT INTO module_permissions (
    user_id,
    company_code,
    module_code,
    can_access,
    can_view,
    can_create,
    can_edit,
    can_delete,
    can_approve,
    created_at,
    updated_at
) VALUES (
    'GENERATED_USER_ID'::uuid,
    'CFPL',
    'OUTWARD',
    true,
    true,
    true,
    true,
    false,
    true,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
);
*/

-- Step 5: Add INWARD module permissions for CDPL
/*
INSERT INTO module_permissions (
    user_id,
    company_code,
    module_code,
    can_access,
    can_view,
    can_create,
    can_edit,
    can_delete,
    can_approve,
    created_at,
    updated_at
) VALUES (
    'GENERATED_USER_ID'::uuid,
    'CDPL',
    'INWARD',
    true,
    true,
    true,
    true,
    false,
    true,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
);
*/

-- Step 6: Add OUTWARD module permissions for CDPL
/*
INSERT INTO module_permissions (
    user_id,
    company_code,
    module_code,
    can_access,
    can_view,
    can_create,
    can_edit,
    can_delete,
    can_approve,
    created_at,
    updated_at
) VALUES (
    'GENERATED_USER_ID'::uuid,
    'CDPL',
    'OUTWARD',
    true,
    true,
    true,
    true,
    false,
    true,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
);
*/

