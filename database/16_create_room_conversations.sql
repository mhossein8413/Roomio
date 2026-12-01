
-- ============================================
-- Roomio Database
-- File: 16_create_room_conversations.sql
-- Description: Create room conversations table
-- ============================================

CREATE TABLE IF NOT EXISTS room_conversations (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Room Relationship
    room_id BIGINT NOT NULL,

    -- Conversation Period
    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMPTZ NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_room_conversations
        PRIMARY KEY (id),

    -- Room Foreign Key
    CONSTRAINT fk_room_conversations_room
        FOREIGN KEY (room_id)
        REFERENCES rooms(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Date Validation
    CONSTRAINT chk_room_conversations_dates
        CHECK (
            ended_at IS NULL
            OR ended_at >= started_at
        )

);

-- Only one active conversation per room
CREATE UNIQUE INDEX IF NOT EXISTS uq_room_conversations_active_room
ON room_conversations(room_id)
WHERE ended_at IS NULL;

-- Index for retrieving conversations of a room
CREATE INDEX IF NOT EXISTS idx_room_conversations_room_created
ON room_conversations(room_id, created_at DESC);
