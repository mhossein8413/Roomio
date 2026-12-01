
-- ============================================
-- Roomio Database
-- File: 18_create_room_tasks.sql
-- Description: Create room tasks table
-- ============================================

CREATE TABLE IF NOT EXISTS room_tasks (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Room Relationship
    room_id BIGINT NOT NULL,

    -- Task Information
    title VARCHAR(150) NOT NULL,
    description TEXT,

    -- Assigned Student's Reservation
    assigned_to_reservation_id BIGINT NULL,

    -- Task Creator
    created_by BIGINT NOT NULL,

    -- Task Status
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',

    -- Task Deadline
    due_at TIMESTAMPTZ NULL,

    -- Completion Information
    completed_at TIMESTAMPTZ NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_room_tasks
        PRIMARY KEY (id),

    -- Room Foreign Key
    CONSTRAINT fk_room_tasks_room
        FOREIGN KEY (room_id)
        REFERENCES rooms(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Assigned Reservation Foreign Key
    CONSTRAINT fk_room_tasks_assigned_reservation
        FOREIGN KEY (assigned_to_reservation_id)
        REFERENCES bed_reservations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Creator Foreign Key
    CONSTRAINT fk_room_tasks_creator
        FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Status Validation
    CONSTRAINT chk_room_tasks_status
        CHECK (
            status IN (
                'PENDING',
                'IN_PROGRESS',
                'COMPLETED',
                'CANCELLED'
            )
        ),

    -- Title Validation
    CONSTRAINT chk_room_tasks_title
        CHECK (TRIM(title) <> ''),

    -- Description Validation
    CONSTRAINT chk_room_tasks_description
        CHECK (
            description IS NULL
            OR TRIM(description) <> ''
        ),

    -- Completion Validation
    CONSTRAINT chk_room_tasks_completion
        CHECK (
            (
                status = 'COMPLETED'
                AND completed_at IS NOT NULL
            )
            OR
            (
                status <> 'COMPLETED'
                AND completed_at IS NULL
            )
        )

);

-- Index for retrieving tasks of a room
CREATE INDEX IF NOT EXISTS idx_room_tasks_room_id
ON room_tasks(room_id);

-- Index for finding tasks assigned to a reservation
CREATE INDEX IF NOT EXISTS idx_room_tasks_assigned_reservation
ON room_tasks(assigned_to_reservation_id);

-- Index for filtering tasks by status
CREATE INDEX IF NOT EXISTS idx_room_tasks_status
ON room_tasks(status);

-- Index for retrieving upcoming tasks
CREATE INDEX IF NOT EXISTS idx_room_tasks_due_at
ON room_tasks(due_at);
