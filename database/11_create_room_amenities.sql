
-- ============================================
-- Roomio Database
-- File: 11_create_room_amenities.sql
-- Description: Create room amenities table
-- ============================================

CREATE TABLE IF NOT EXISTS room_amenities (

    -- Room Relationship
    room_id BIGINT NOT NULL,

    -- Amenity Relationship
    amenity_id BIGINT NOT NULL,

    -- User who assigned the amenity
    created_by BIGINT NOT NULL,

    -- Timestamp
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Composite Primary Key
    CONSTRAINT pk_room_amenities
        PRIMARY KEY (room_id, amenity_id),

    -- Room Foreign Key
    CONSTRAINT fk_room_amenities_room
        FOREIGN KEY (room_id)
        REFERENCES rooms(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Amenity Foreign Key
    CONSTRAINT fk_room_amenities_amenity
        FOREIGN KEY (amenity_id)
        REFERENCES amenities(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Creator Foreign Key
    CONSTRAINT fk_room_amenities_created_by
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT

);

-- Index for finding rooms that have a specific amenity
CREATE INDEX IF NOT EXISTS idx_room_amenities_amenity_id
ON room_amenities(amenity_id);
