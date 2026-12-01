
-- ============================================
-- Roomio Database
-- File: 15_create_room_reviews.sql
-- Description: Create room reviews table
-- ============================================

CREATE TABLE IF NOT EXISTS room_reviews (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Related Reservation
    reservation_id BIGINT NOT NULL,

    -- Review Information
    rating SMALLINT NOT NULL,
    comment TEXT,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_room_reviews
        PRIMARY KEY (id),

    -- Reservation Foreign Key
    CONSTRAINT fk_room_reviews_reservation
        FOREIGN KEY (reservation_id)
        REFERENCES bed_reservations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- One Room Review Per Reservation
    CONSTRAINT uq_room_reviews_reservation
        UNIQUE (reservation_id),

    -- Rating Validation
    CONSTRAINT chk_room_reviews_rating
        CHECK (rating BETWEEN 1 AND 5),

    -- Comment Validation
    CONSTRAINT chk_room_reviews_comment
        CHECK (
            comment IS NULL
            OR TRIM(comment) <> ''
        )

);
