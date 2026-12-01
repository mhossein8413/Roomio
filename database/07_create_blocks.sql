
-- ============================================
-- Roomio Database
-- File: 07_create_blocks.sql
-- Description: Create blocks table
-- ============================================

CREATE TABLE IF NOT EXISTS blocks (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Organization Relationship
    organization_id BIGINT NOT NULL,

    -- Block Information
    name VARCHAR(100) NOT NULL,
    description TEXT,

    -- Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Creator
    created_by BIGINT NOT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_blocks
        PRIMARY KEY (id),

    -- Organization Foreign Key
    CONSTRAINT fk_blocks_organization
        FOREIGN KEY (organization_id)
        REFERENCES organizations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Creator Foreign Key
    CONSTRAINT fk_blocks_created_by
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Name Validation
    CONSTRAINT chk_blocks_name
        CHECK (TRIM(name) <> '')

);

-- Unique block name within each organization
CREATE UNIQUE INDEX IF NOT EXISTS uq_blocks_org_name
ON blocks (
    organization_id,
    LOWER(TRIM(name))
);
