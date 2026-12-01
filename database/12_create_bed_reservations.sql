
-- ============================================
-- Roomio Database
-- File: 12_create_bed_reservations.sql
-- Description: Create bed reservations table
-- ============================================

-- Required for exclusion constraints
CREATE EXTENSION IF NOT EXISTS btree_gist;


CREATE TABLE IF NOT EXISTS bed_reservations (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Student and Bed Relationships
    student_profile_id BIGINT NOT NULL,
    bed_id BIGINT NOT NULL,

    -- Reservation Period
    start_date DATE NOT NULL,
    end_date DATE NULL,

    -- Reservation Status
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',

    -- Review Information
    reviewed_by BIGINT NULL,
    reviewed_at TIMESTAMPTZ NULL,
    decision_note TEXT,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,


    -- Primary Key
    CONSTRAINT pk_bed_reservations
        PRIMARY KEY (id),


    -- Student Profile Foreign Key
    CONSTRAINT fk_bed_reservations_student
        FOREIGN KEY (student_profile_id)
        REFERENCES student_profiles(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,


    -- Bed Foreign Key
    CONSTRAINT fk_bed_reservations_bed
        FOREIGN KEY (bed_id)
        REFERENCES beds(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,


    -- Reviewer Foreign Key
    CONSTRAINT fk_bed_reservations_reviewer
        FOREIGN KEY (reviewed_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,


    -- Status Validation
    CONSTRAINT chk_bed_reservations_status
        CHECK (
            status IN (
                'PENDING',
                'APPROVED',
                'REJECTED',
                'CANCELLED',
                'COMPLETED'
            )
        ),


    -- Date Validation
    CONSTRAINT chk_bed_reservations_dates
        CHECK (
            end_date IS NULL
            OR end_date > start_date
        ),


    -- Reviewer and Review Date Must Both Be NULL or NOT NULL
    CONSTRAINT chk_bed_reservations_review_pair
        CHECK (
            (reviewed_by IS NULL AND reviewed_at IS NULL)
            OR
            (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL)
        ),


    -- Reviewed Status Validation
    CONSTRAINT chk_bed_reservations_review_status
        CHECK (
            status NOT IN (
                'APPROVED',
                'REJECTED',
                'COMPLETED'
            )
            OR
            (
                reviewed_by IS NOT NULL
                AND reviewed_at IS NOT NULL
            )
        ),


    -- Completed Reservation Must Have End Date
    CONSTRAINT chk_bed_reservations_completed
        CHECK (
            status <> 'COMPLETED'
            OR end_date IS NOT NULL
        ),


    -- Pending Reservations Cannot Be Reviewed
    CONSTRAINT chk_bed_reservations_pending
        CHECK (
            status <> 'PENDING'
            OR (
                reviewed_by IS NULL
                AND reviewed_at IS NULL
            )
        )

);


-- Prevent overlapping approved reservations for the same bed
ALTER TABLE bed_reservations
ADD CONSTRAINT ex_bed_reservations_bed_period
EXCLUDE USING GIST (
    bed_id WITH =,
    daterange(start_date, end_date, '[)') WITH &&
)
WHERE (
    status IN ('APPROVED', 'COMPLETED')
);


-- Prevent overlapping approved reservations for the same student
ALTER TABLE bed_reservations
ADD CONSTRAINT ex_bed_reservations_student_period
EXCLUDE USING GIST (
    student_profile_id WITH =,
    daterange(start_date, end_date, '[)') WITH &&
)
WHERE (
    status IN ('APPROVED', 'COMPLETED')
);


-- Indexes
CREATE INDEX IF NOT EXISTS idx_bed_reservations_student
ON bed_reservations(student_profile_id);

CREATE INDEX IF NOT EXISTS idx_bed_reservations_bed
ON bed_reservations(bed_id);

CREATE INDEX IF NOT EXISTS idx_bed_reservations_status
ON bed_reservations(status);

