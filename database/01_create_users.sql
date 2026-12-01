
-- ============================================
-- Roomio Database
-- File: 01_create_users.sql
-- Description: Create users table
-- ============================================

CREATE TABLE IF NOT EXISTS users (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Basic Information
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,

    -- Authentication Information
    email VARCHAR(254) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,

    -- User Permissions and Status
    is_super_admin BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Verification Information
    email_verified_at TIMESTAMPTZ NULL,

    -- Login Information
    last_login_at TIMESTAMPTZ NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Constraints
    CONSTRAINT pk_users PRIMARY KEY (id),

    CONSTRAINT chk_users_first_name
        CHECK (TRIM(first_name) <> ''),

    CONSTRAINT chk_users_last_name
        CHECK (TRIM(last_name) <> ''),

    CONSTRAINT chk_users_email
        CHECK (TRIM(email) <> ''),

    CONSTRAINT chk_users_password_hash
        CHECK (TRIM(password_hash) <> '')

);

-- Email must be unique regardless of letter case
CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email
ON users (LOWER(TRIM(email)));
