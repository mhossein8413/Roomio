
-- ============================================
-- Roomio Database
-- File: 02_create_organizations.sql
-- Description: Create organizations table
-- ============================================

CREATE TABLE IF NOT EXISTS organizations (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Organization Information
    name VARCHAR(150) NOT NULL,
    organization_type VARCHAR(30) NOT NULL,
    description TEXT,

    -- Contact Information
    contact_phone VARCHAR(20),
    contact_email VARCHAR(254),
    address TEXT,

    -- Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Creator (Super Admin)
    created_by BIGINT NOT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Constraints
    CONSTRAINT pk_organizations
        PRIMARY KEY (id),

    CONSTRAINT fk_organizations_created_by
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    CONSTRAINT chk_organizations_name
        CHECK (TRIM(name) <> ''),

    CONSTRAINT chk_organizations_type
        CHECK (
            organization_type IN (
                'UNIVERSITY',
                'PRIVATE_OPERATOR',
                'INDIVIDUAL_OWNER'
            )
        ),

    CONSTRAINT chk_organizations_phone
        CHECK (
            contact_phone IS NULL
            OR TRIM(contact_phone) <> ''
        ),

    CONSTRAINT chk_organizations_email
        CHECK (
            contact_email IS NULL
            OR TRIM(contact_email) <> ''
        )
);
