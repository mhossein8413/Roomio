-- ============================================================
-- Roomio Database
-- File: 20_extend_relocation_requests.sql
-- Purpose:
--   Support the frontend relocation workflow:
--   1) the target resident accepts/rejects a bed swap;
--   2) the organization admin reviews accepted requests;
--   3) an approved swap stores the resulting reservations for
--      both students.
--
-- Safe to run on an existing database. Existing requests are
--   treated as NOT_REQUIRED for target-student approval.
-- ============================================================

BEGIN;

ALTER TABLE public.relocation_requests
    ADD COLUMN IF NOT EXISTS target_reservation_id BIGINT NULL,
    ADD COLUMN IF NOT EXISTS target_student_response VARCHAR(20) NOT NULL DEFAULT 'NOT_REQUIRED',
    ADD COLUMN IF NOT EXISTS target_student_responded_at TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS target_student_note TEXT NULL,
    ADD COLUMN IF NOT EXISTS resulting_target_reservation_id BIGINT NULL;

-- Keep foreign keys idempotent when this upgrade is re-run.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'fk_relocation_target_reservation'
          AND conrelid = 'public.relocation_requests'::regclass
    ) THEN
        ALTER TABLE public.relocation_requests
            ADD CONSTRAINT fk_relocation_target_reservation
            FOREIGN KEY (target_reservation_id)
            REFERENCES public.bed_reservations(id)
            ON UPDATE RESTRICT
            ON DELETE RESTRICT;
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'fk_relocation_resulting_target_reservation'
          AND conrelid = 'public.relocation_requests'::regclass
    ) THEN
        ALTER TABLE public.relocation_requests
            ADD CONSTRAINT fk_relocation_resulting_target_reservation
            FOREIGN KEY (resulting_target_reservation_id)
            REFERENCES public.bed_reservations(id)
            ON UPDATE RESTRICT
            ON DELETE RESTRICT;
    END IF;
END;
$$;

-- Add the student-consent waiting state.
ALTER TABLE public.relocation_requests
    DROP CONSTRAINT IF EXISTS chk_relocation_status;

ALTER TABLE public.relocation_requests
    ADD CONSTRAINT chk_relocation_status
    CHECK (
        status IN (
            'WAITING_STUDENT',
            'PENDING',
            'APPROVED',
            'REJECTED',
            'CANCELLED'
        )
    );

-- Validate target-resident response data.
ALTER TABLE public.relocation_requests
    DROP CONSTRAINT IF EXISTS chk_relocation_target_student_response;

ALTER TABLE public.relocation_requests
    ADD CONSTRAINT chk_relocation_target_student_response
    CHECK (
        (
            target_student_response = 'NOT_REQUIRED'
            AND target_reservation_id IS NULL
            AND target_student_responded_at IS NULL
        )
        OR
        (
            target_student_response = 'PENDING'
            AND target_reservation_id IS NOT NULL
            AND target_student_responded_at IS NULL
        )
        OR
        (
            target_student_response IN ('ACCEPTED', 'REJECTED')
            AND target_reservation_id IS NOT NULL
            AND target_student_responded_at IS NOT NULL
        )
    );

-- WAITING_STUDENT requests must have an identified current resident.
ALTER TABLE public.relocation_requests
    DROP CONSTRAINT IF EXISTS chk_relocation_waiting_student;

ALTER TABLE public.relocation_requests
    ADD CONSTRAINT chk_relocation_waiting_student
    CHECK (
        status <> 'WAITING_STUDENT'
        OR (
            requested_bed_id IS NOT NULL
            AND target_student_response = 'PENDING'
            AND reviewed_by IS NULL
            AND reviewed_at IS NULL
        )
    );

-- A request can reach the manager only after resident approval,
-- or immediately when the destination bed is empty.
ALTER TABLE public.relocation_requests
    DROP CONSTRAINT IF EXISTS chk_relocation_pending_student_response;

ALTER TABLE public.relocation_requests
    ADD CONSTRAINT chk_relocation_pending_student_response
    CHECK (
        status <> 'PENDING'
        OR target_student_response IN ('NOT_REQUIRED', 'ACCEPTED')
    );

-- APPROVED is always an administrator decision.
-- REJECTED can be either an administrator rejection or a target
-- resident rejection (in that case reviewed_by/reviewed_at stay NULL).
ALTER TABLE public.relocation_requests
    DROP CONSTRAINT IF EXISTS chk_relocation_review_status;

ALTER TABLE public.relocation_requests
    ADD CONSTRAINT chk_relocation_review_status
    CHECK (
        (
            status = 'APPROVED'
            AND reviewed_by IS NOT NULL
            AND reviewed_at IS NOT NULL
            AND target_student_response IN ('NOT_REQUIRED', 'ACCEPTED')
        )
        OR
        (
            status = 'REJECTED'
            AND (
                (
                    reviewed_by IS NOT NULL
                    AND reviewed_at IS NOT NULL
                    AND target_student_response IN ('NOT_REQUIRED', 'ACCEPTED')
                )
                OR
                (
                    reviewed_by IS NULL
                    AND reviewed_at IS NULL
                    AND target_student_response = 'REJECTED'
                    AND target_student_responded_at IS NOT NULL
                )
            )
        )
        OR status NOT IN ('APPROVED', 'REJECTED')
    );

-- An approved occupied-bed swap creates one resulting reservation
-- for each student. An empty-bed relocation creates only the
-- requesting student's resulting reservation.
ALTER TABLE public.relocation_requests
    DROP CONSTRAINT IF EXISTS chk_relocation_result;

ALTER TABLE public.relocation_requests
    ADD CONSTRAINT chk_relocation_result
    CHECK (
        (
            status = 'APPROVED'
            AND resulting_reservation_id IS NOT NULL
            AND (
                (
                    target_student_response = 'ACCEPTED'
                    AND resulting_target_reservation_id IS NOT NULL
                )
                OR
                (
                    target_student_response = 'NOT_REQUIRED'
                    AND resulting_target_reservation_id IS NULL
                )
            )
        )
        OR
        (
            status <> 'APPROVED'
            AND resulting_reservation_id IS NULL
            AND resulting_target_reservation_id IS NULL
        )
    );

-- Resulting records must be different from the source reservations.
ALTER TABLE public.relocation_requests
    DROP CONSTRAINT IF EXISTS chk_relocation_different_reservations;

ALTER TABLE public.relocation_requests
    ADD CONSTRAINT chk_relocation_different_reservations
    CHECK (
        (resulting_reservation_id IS NULL
         OR resulting_reservation_id <> current_reservation_id)
        AND
        (resulting_target_reservation_id IS NULL
         OR resulting_target_reservation_id <> target_reservation_id)
    );

-- Prevent a requester from opening two active relocation requests
-- at the same time, whether one awaits the resident or the manager.
DROP INDEX IF EXISTS public.uq_relocation_pending_reservation;

CREATE UNIQUE INDEX uq_relocation_pending_reservation
ON public.relocation_requests(current_reservation_id)
WHERE status IN ('WAITING_STUDENT', 'PENDING');

CREATE INDEX IF NOT EXISTS idx_relocation_target_reservation
ON public.relocation_requests(target_reservation_id)
WHERE status = 'WAITING_STUDENT';

COMMIT;
