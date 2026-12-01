
-- ============================================
-- Roomio Database
-- File: 10_create_amenities.sql
-- Description: Create amenities table
-- ============================================

CREATE TABLE IF NOT EXISTS amenities (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Amenity Information
    code VARCHAR(50) NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT,

    -- Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_amenities
        PRIMARY KEY (id),

    -- Unique Amenity Code
    CONSTRAINT uq_amenities_code
        UNIQUE (code),

    -- Code Validation
    CONSTRAINT chk_amenities_code
        CHECK (code ~ '^[A-Z][A-Z0-9_]*$'),

    -- Name Validation
    CONSTRAINT chk_amenities_name
        CHECK (TRIM(name) <> '')

);
