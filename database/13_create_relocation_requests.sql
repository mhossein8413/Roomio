
-- ============================================
-- Roomio Database
-- File: 13_create_relocation_requests.sql
-- Description: Create relocation requests table
-- ============================================

CREATE TABLE IF NOT EXISTS relocation_requests (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Current Reservation
    current_reservation_id BIGINT NOT NULL,

    -- Requested Destination
    requested_bed_id BIGINT NULL,
    requested_move_date DATE NULL,

    -- Request Information
    reason TEXT NOT NULL,

    -- Request Status
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',

    -- Review Information
    reviewed_by BIGINT NULL,
    reviewed_at TIMESTAMPTZ NULL,
    decision_note TEXT,

    -- New Reservation After Approval
    resulting_reservation_id BIGINT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_relocation_requests
        PRIMARY KEY (id),

    -- Current Reservation Foreign Key
    CONSTRAINT fk_relocation_current_reservation
        FOREIGN KEY (current_reservation_id)
        REFERENCES bed_reservations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Requested Bed Foreign Key
    CONSTRAINT fk_relocation_requested_bed
        FOREIGN KEY (requested_bed_id)
        REFERENCES beds(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Reviewer Foreign Key
    CONSTRAINT fk_relocation_reviewed_by
        FOREIGN KEY (reviewed_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Resulting Reservation Foreign Key
    CONSTRAINT fk_relocation_resulting_reservation
        FOREIGN KEY (resulting_reservation_id)
        REFERENCES bed_reservations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Status Validation
    CONSTRAINT chk_relocation_status
        CHECK (
            status IN (
                'PENDING',
                'APPROVED',
                'REJECTED',
                'CANCELLED'
            )
        ),

    -- Reason Validation
    CONSTRAINT chk_relocation_reason
        CHECK (TRIM(reason) <> ''),

    -- Review Information Validation
    CONSTRAINT chk_relocation_review_pair
        CHECK (
            (reviewed_by IS NULL AND reviewed_at IS NULL)
            OR
            (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL)
        ),

    -- Approved and Rejected Requests Must Be Reviewed
    CONSTRAINT chk_relocation_review_status
        CHECK (
            status NOT IN ('APPROVED', 'REJECTED')
            OR (
                reviewed_by IS NOT NULL
                AND reviewed_at IS NOT NULL
            )
        ),

    -- Resulting Reservation Validation
    CONSTRAINT chk_relocation_result
        CHECK (
            (
                status = 'APPROVED'
                AND resulting_reservation_id IS NOT NULL
            )
            OR
            (
                status <> 'APPROVED'
                AND resulting_reservation_id IS NULL
            )
        ),

    -- Prevent Linking the Same Reservation
    CONSTRAINT chk_relocation_different_reservations
        CHECK (
            resulting_reservation_id IS NULL
            OR resulting_reservation_id <> current_reservation_id
        )

);

-- Index for finding requests by current reservation
CREATE INDEX IF NOT EXISTS idx_relocation_current_reservation
ON relocation_requests(current_reservation_id);

-- Index for finding requests by requested bed
CREATE INDEX IF NOT EXISTS idx_relocation_requested_bed
ON relocation_requests(requested_bed_id);

-- Index for filtering requests by status
CREATE INDEX IF NOT EXISTS idx_relocation_status
ON relocation_requests(status);

-- Only one pending relocation request per current reservation
CREATE UNIQUE INDEX IF NOT EXISTS uq_relocation_pending_reservation
ON relocation_requests(current_reservation_id)
WHERE status = 'PENDING';
