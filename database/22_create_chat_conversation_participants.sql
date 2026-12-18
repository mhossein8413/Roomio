-- ============================================
-- Roomio Database
-- File: 22_create_chat_conversation_participants.sql
-- Description: Track student membership in room conversations
-- ============================================

BEGIN;

CREATE TABLE IF NOT EXISTS public.room_conversation_participants (
    id BIGINT GENERATED ALWAYS AS IDENTITY,
    conversation_id BIGINT NOT NULL,
    student_profile_id BIGINT NOT NULL,
    joined_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    left_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_room_conversation_participants
        PRIMARY KEY (id),

    CONSTRAINT fk_room_conversation_participants_conversation
        FOREIGN KEY (conversation_id)
        REFERENCES public.room_conversations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    CONSTRAINT fk_room_conversation_participants_student
        FOREIGN KEY (student_profile_id)
        REFERENCES public.student_profiles(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    CONSTRAINT uq_room_conversation_participants_conversation_student
        UNIQUE (conversation_id, student_profile_id),

    CONSTRAINT chk_room_conversation_participants_dates
        CHECK (left_at IS NULL OR left_at >= joined_at)
);

-- A student can belong to only one active room conversation at a time.
-- Historical memberships remain available for read-only access to that period.
CREATE UNIQUE INDEX IF NOT EXISTS uq_room_conversation_participants_active_student
    ON public.room_conversation_participants(student_profile_id)
    WHERE left_at IS NULL;

CREATE INDEX IF NOT EXISTS idx_room_conversation_participants_conversation_joined
    ON public.room_conversation_participants(conversation_id, joined_at, id);

CREATE INDEX IF NOT EXISTS idx_room_conversation_participants_student_joined
    ON public.room_conversation_participants(student_profile_id, joined_at DESC, id DESC);

COMMIT;
