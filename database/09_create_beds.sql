
-- ============================================
-- Roomio Database
-- File: 09_create_beds.sql
-- Description: Create beds table
-- ============================================

CREATE TABLE IF NOT EXISTS beds (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Room Relationship
    room_id BIGINT NOT NULL,

    -- Bed Information
    bed_number VARCHAR(20) NOT NULL,
    description TEXT,

    -- Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Creator
    created_by BIGINT NOT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_beds
        PRIMARY KEY (id),

    -- Room Foreign Key
    CONSTRAINT fk_beds_room
        FOREIGN KEY (room_id)
        REFERENCES rooms(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Creator Foreign Key
    CONSTRAINT fk_beds_created_by
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Bed Number Validation
    CONSTRAINT chk_beds_number
        CHECK (TRIM(bed_number) <> '')

);

-- Unique bed number within each room
CREATE UNIQUE INDEX IF NOT EXISTS uq_beds_room_number
ON beds (
    room_id,
    LOWER(TRIM(bed_number))
);

-- Index for finding beds in a room
CREATE INDEX IF NOT EXISTS idx_beds_room_id
ON beds(room_id);
