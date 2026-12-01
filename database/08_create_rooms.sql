
-- ============================================
-- Roomio Database
-- File: 08_create_rooms.sql
-- Description: Create rooms table
-- ============================================

CREATE TABLE IF NOT EXISTS rooms (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Block Relationship
    block_id BIGINT NOT NULL,

    -- Room Information
    room_number VARCHAR(20) NOT NULL,
    floor_number SMALLINT,
    description TEXT,

    -- Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    -- Creator
    created_by BIGINT NOT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_rooms
        PRIMARY KEY (id),

    -- Block Foreign Key
    CONSTRAINT fk_rooms_block
        FOREIGN KEY (block_id)
        REFERENCES blocks(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Creator Foreign Key
    CONSTRAINT fk_rooms_created_by
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Room Number Validation
    CONSTRAINT chk_rooms_room_number
        CHECK (TRIM(room_number) <> '')

);

-- Unique room number within each block
CREATE UNIQUE INDEX IF NOT EXISTS uq_rooms_block_number
ON rooms (
    block_id,
    LOWER(TRIM(room_number))
);
