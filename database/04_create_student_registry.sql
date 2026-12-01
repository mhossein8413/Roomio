
-- ============================================
-- Roomio Database
-- File: 04_create_student_registry.sql
-- Description: Create student registry table
-- ============================================

CREATE TABLE IF NOT EXISTS student_registry (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Organization
    organization_id BIGINT NOT NULL,

    -- Student Information
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    student_number VARCHAR(50) NOT NULL,
    national_id_hash CHAR(64) NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    student_email VARCHAR(254) NOT NULL,

    -- Linked User Account
    user_id BIGINT NULL,

    -- Verification
    verification_status VARCHAR(20)
        NOT NULL DEFAULT 'PENDING',

    -- Registration Information
    created_by BIGINT NOT NULL,
    claimed_at TIMESTAMPTZ NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_student_registry
        PRIMARY KEY (id),

    -- Organization Foreign Key
    CONSTRAINT fk_student_registry_organization
        FOREIGN KEY (organization_id)
        REFERENCES organizations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- User Foreign Key
    CONSTRAINT fk_student_registry_user
        FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Creator Foreign Key
    CONSTRAINT fk_student_registry_created_by
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Verification Status
    CONSTRAINT chk_student_registry_status
        CHECK (
            verification_status IN (
                'PENDING',
                'VERIFIED',
                'REVOKED'
            )
        ),

    -- Valid Registration State
    CONSTRAINT chk_student_registry_claim
        CHECK (
            (
                verification_status = 'PENDING'
                AND user_id IS NULL
                AND claimed_at IS NULL
            )
            OR
            (
                verification_status = 'VERIFIED'
                AND user_id IS NOT NULL
                AND claimed_at IS NOT NULL
            )
            OR
            (
                verification_status = 'REVOKED'
            )
        ),

    -- Required Text Validation
    CONSTRAINT chk_student_registry_first_name
        CHECK (TRIM(first_name) <> ''),

    CONSTRAINT chk_student_registry_last_name
        CHECK (TRIM(last_name) <> ''),

    CONSTRAINT chk_student_registry_student_number
        CHECK (TRIM(student_number) <> ''),

    CONSTRAINT chk_student_registry_phone
        CHECK (TRIM(phone_number) <> ''),

    CONSTRAINT chk_student_registry_email
        CHECK (TRIM(student_email) <> ''),

    CONSTRAINT chk_student_registry_national_hash
        CHECK (national_id_hash ~ '^[0-9a-f]{64}$'),

    -- Unique Student Per Organization
    CONSTRAINT uq_student_registry_org_number
        UNIQUE (organization_id, student_number),

    CONSTRAINT uq_student_registry_org_national_id
        UNIQUE (organization_id, national_id_hash),

    CONSTRAINT uq_student_registry_org_user
        UNIQUE (organization_id, user_id)

);

-- Case-insensitive unique student email per organization
CREATE UNIQUE INDEX IF NOT EXISTS uq_student_registry_org_email
ON student_registry (
    organization_id,
    LOWER(TRIM(student_email))
);

-- Index for admin-created records
CREATE INDEX IF NOT EXISTS idx_student_registry_created_by
ON student_registry(created_by);
