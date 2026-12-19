
-- =========================================
-- AURA: MEMORY SYSTEM
-- PostgreSQL
-- =========================================

-- Store conversations belonging to AURA users.
CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT 'default_user',
    title TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Store messages within each conversation.
CREATE TABLE IF NOT EXISTS conversation_messages (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversation_id UUID NOT NULL
        REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL
        CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Store persistent information extracted from conversations.
CREATE TABLE IF NOT EXISTS user_memories (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id TEXT NOT NULL DEFAULT 'default_user',
    memory_text TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'general',
    source_conversation_id UUID
        REFERENCES conversations(id) ON DELETE SET NULL,
    importance SMALLINT NOT NULL DEFAULT 3
        CHECK (importance BETWEEN 1 AND 5),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- Improve conversation message retrieval.
CREATE INDEX IF NOT EXISTS idx_conversations_user_updated
    ON conversations(user_id, updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_messages_conversation_created
    ON conversation_messages(conversation_id, created_at);

-- Improve long-term memory retrieval.
CREATE INDEX IF NOT EXISTS idx_memories_user_active
    ON user_memories(user_id, is_active, importance DESC);

CREATE INDEX IF NOT EXISTS idx_memories_category
    ON user_memories(user_id, category);
