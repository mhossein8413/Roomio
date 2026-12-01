
-- ============================================
-- Roomio Database
-- File: 14_create_student_reviews.sql
-- Description: Create student reviews table
-- ============================================

CREATE TABLE IF NOT EXISTS student_reviews (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Reviewer and Reviewed Reservations
    reviewer_reservation_id BIGINT NOT NULL,
    reviewed_reservation_id BIGINT NOT NULL,

    -- Review Information
    rating SMALLINT NOT NULL,
    comment TEXT,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_student_reviews
        PRIMARY KEY (id),

    -- Reviewer Reservation Foreign Key
    CONSTRAINT fk_student_reviews_reviewer
        FOREIGN KEY (reviewer_reservation_id)
        REFERENCES bed_reservations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Reviewed Reservation Foreign Key
    CONSTRAINT fk_student_reviews_reviewed
        FOREIGN KEY (reviewed_reservation_id)
        REFERENCES bed_reservations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Rating Validation
    CONSTRAINT chk_student_reviews_rating
        CHECK (rating BETWEEN 1 AND 5),

    -- Prevent Same Reservation Review
    CONSTRAINT chk_student_reviews_different_reservations
        CHECK (
            reviewer_reservation_id <> reviewed_reservation_id
        ),

    -- Prevent Duplicate Review for the Same Stay Pair
    CONSTRAINT uq_student_reviews_reservation_pair
        UNIQUE (
            reviewer_reservation_id,
            reviewed_reservation_id
        ),

    -- Comment Validation
    CONSTRAINT chk_student_reviews_comment
        CHECK (
            comment IS NULL
            OR TRIM(comment) <> ''
        )

);

-- Index for finding reviews received by a reservation
CREATE INDEX IF NOT EXISTS idx_student_reviews_reviewed
ON student_reviews(reviewed_reservation_id);

