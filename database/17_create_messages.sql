
-- ============================================
-- Roomio Database
-- File: 17_create_messages.sql
-- Description: Create messages table
-- ============================================

CREATE TABLE IF NOT EXISTS messages (

    -- Primary Key
    id BIGINT GENERATED ALWAYS AS IDENTITY,

    -- Conversation Relationship
    conversation_id BIGINT NOT NULL,

    -- Sender Relationship
    sender_user_id BIGINT NOT NULL,

    -- Message Content
    content TEXT NOT NULL,

    -- Timestamps
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Primary Key
    CONSTRAINT pk_messages
        PRIMARY KEY (id),

    -- Conversation Foreign Key
    CONSTRAINT fk_messages_conversation
        FOREIGN KEY (conversation_id)
        REFERENCES room_conversations(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Sender Foreign Key
    CONSTRAINT fk_messages_sender
        FOREIGN KEY (sender_user_id)
        REFERENCES users(id)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,

    -- Content Validation
    CONSTRAINT chk_messages_content
        CHECK (TRIM(content) <> '')

);

-- Retrieve messages of a conversation in chronological order
CREATE INDEX IF NOT EXISTS idx_messages_conversation_created
ON messages(conversation_id, created_at, id);

-- Find messages sent by a specific user
CREATE INDEX IF NOT EXISTS idx_messages_sender
ON messages(sender_user_id);
