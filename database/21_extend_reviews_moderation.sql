-- ============================================================
-- Roomio Database
-- File: 21_extend_reviews_moderation.sql
-- Description:
--   Add moderation workflow to room_reviews and student_reviews.
--   New reviews are PENDING until an organization administrator
--   publishes or hides them.
-- ============================================================

BEGIN;

-- ------------------------------------------------------------
-- 1. Room review moderation fields
-- ------------------------------------------------------------
ALTER TABLE public.room_reviews
    ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    ADD COLUMN IF NOT EXISTS reviewed_by BIGINT NULL,
    ADD COLUMN IF NOT EXISTS reviewed_at TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS moderation_note TEXT NULL;

-- ------------------------------------------------------------
-- 2. Student review moderation fields
-- ------------------------------------------------------------
ALTER TABLE public.student_reviews
    ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    ADD COLUMN IF NOT EXISTS reviewed_by BIGINT NULL,
    ADD COLUMN IF NOT EXISTS reviewed_at TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS moderation_note TEXT NULL;

-- ------------------------------------------------------------
-- 3. Add constraints idempotently for room_reviews
-- ------------------------------------------------------------
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_room_reviews_moderation_status'
          AND conrelid = 'public.room_reviews'::regclass
    ) THEN
        ALTER TABLE public.room_reviews
            ADD CONSTRAINT chk_room_reviews_moderation_status
            CHECK (status IN ('PENDING', 'PUBLISHED', 'HIDDEN'));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_room_reviews_moderation_review_pair'
          AND conrelid = 'public.room_reviews'::regclass
    ) THEN
        ALTER TABLE public.room_reviews
            ADD CONSTRAINT chk_room_reviews_moderation_review_pair
            CHECK (
                (reviewed_by IS NULL AND reviewed_at IS NULL)
                OR
                (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL)
            );
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_room_reviews_moderated_status'
          AND conrelid = 'public.room_reviews'::regclass
    ) THEN
        ALTER TABLE public.room_reviews
            ADD CONSTRAINT chk_room_reviews_moderated_status
            CHECK (
                status = 'PENDING'
                OR (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL)
            );
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_room_reviews_moderation_note'
          AND conrelid = 'public.room_reviews'::regclass
    ) THEN
        ALTER TABLE public.room_reviews
            ADD CONSTRAINT chk_room_reviews_moderation_note
            CHECK (
                moderation_note IS NULL
                OR BTRIM(moderation_note) <> ''
            );
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_room_reviews_reviewed_by'
          AND conrelid = 'public.room_reviews'::regclass
    ) THEN
        ALTER TABLE public.room_reviews
            ADD CONSTRAINT fk_room_reviews_reviewed_by
            FOREIGN KEY (reviewed_by)
            REFERENCES public.users(id)
            ON UPDATE RESTRICT
            ON DELETE RESTRICT;
    END IF;
END $$;

-- ------------------------------------------------------------
-- 4. Add constraints idempotently for student_reviews
-- ------------------------------------------------------------
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_student_reviews_moderation_status'
          AND conrelid = 'public.student_reviews'::regclass
    ) THEN
        ALTER TABLE public.student_reviews
            ADD CONSTRAINT chk_student_reviews_moderation_status
            CHECK (status IN ('PENDING', 'PUBLISHED', 'HIDDEN'));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_student_reviews_moderation_review_pair'
          AND conrelid = 'public.student_reviews'::regclass
    ) THEN
        ALTER TABLE public.student_reviews
            ADD CONSTRAINT chk_student_reviews_moderation_review_pair
            CHECK (
                (reviewed_by IS NULL AND reviewed_at IS NULL)
                OR
                (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL)
            );
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_student_reviews_moderated_status'
          AND conrelid = 'public.student_reviews'::regclass
    ) THEN
        ALTER TABLE public.student_reviews
            ADD CONSTRAINT chk_student_reviews_moderated_status
            CHECK (
                status = 'PENDING'
                OR (reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL)
            );
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_student_reviews_moderation_note'
          AND conrelid = 'public.student_reviews'::regclass
    ) THEN
        ALTER TABLE public.student_reviews
            ADD CONSTRAINT chk_student_reviews_moderation_note
            CHECK (
                moderation_note IS NULL
                OR BTRIM(moderation_note) <> ''
            );
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_student_reviews_reviewed_by'
          AND conrelid = 'public.student_reviews'::regclass
    ) THEN
        ALTER TABLE public.student_reviews
            ADD CONSTRAINT fk_student_reviews_reviewed_by
            FOREIGN KEY (reviewed_by)
            REFERENCES public.users(id)
            ON UPDATE RESTRICT
            ON DELETE RESTRICT;
    END IF;
END $$;

-- ------------------------------------------------------------
-- 5. Indexes for student-facing and admin moderation queries
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_room_reviews_status_created
    ON public.room_reviews (status, created_at DESC, id DESC);

CREATE INDEX IF NOT EXISTS idx_room_reviews_pending_created
    ON public.room_reviews (created_at DESC, id DESC)
    WHERE status = 'PENDING';

CREATE INDEX IF NOT EXISTS idx_student_reviews_status_created
    ON public.student_reviews (status, created_at DESC, id DESC);

CREATE INDEX IF NOT EXISTS idx_student_reviews_pending_created
    ON public.student_reviews (created_at DESC, id DESC)
    WHERE status = 'PENDING';

-- Existing reservation indexes remain in place.
-- reviewed_by FKs are indexed for moderation audit lookups.
CREATE INDEX IF NOT EXISTS idx_room_reviews_reviewed_by
    ON public.room_reviews (reviewed_by)
    WHERE reviewed_by IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_student_reviews_reviewed_by
    ON public.student_reviews (reviewed_by)
    WHERE reviewed_by IS NOT NULL;

COMMIT;
