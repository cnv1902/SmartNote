-- Kích hoạt pgvector extension (phải chạy trước)
CREATE EXTENSION IF NOT EXISTS vector;

-- 1. BẢNG NGƯỜI DÙNG (Giữ nguyên)
CREATE TABLE users (
    id BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    email VARCHAR(120) NOT NULL UNIQUE,
    display_name VARCHAR(100) NOT NULL,
    prefs JSONB DEFAULT '{"language": "vi", "theme": "light", "auto_categorize": true}',
    created_utc TIMESTAMPTZ DEFAULT NOW(),
    updated_utc TIMESTAMPTZ DEFAULT NOW(),
    last_active_utc TIMESTAMPTZ,
    
    INDEX idx_users_active (last_active_utc),
    INDEX idx_users_created (created_utc)
);

-- 2. BẢNG XÁC THỰC (Giữ nguyên)
CREATE TABLE user_auth (
    user_id BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    pwd_hash VARCHAR(72) NOT NULL,
    current_refresh_token VARCHAR(256),
    token_expiry_utc TIMESTAMPTZ,
    pwd_changed_utc TIMESTAMPTZ DEFAULT NOW(),
    
    INDEX idx_auth_token (current_refresh_token),
    INDEX idx_auth_expiry (token_expiry_utc)
);

-- 3. BẢNG GHI CHÚ (CORE) - CẬP NHẬT ĐA NGUỒN
CREATE TABLE notes (
    id BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- 📝 CONTENT - ĐA NGUỒN
    title VARCHAR(250) NOT NULL,
    content TEXT NOT NULL,                    -- HTML từ React Quill (có thể chứa ảnh)
    clean_text_content TEXT,                  -- Text thuần từ content (loại bỏ HTML)
    note_type VARCHAR(10) DEFAULT 'text' CHECK (note_type IN ('text', 'image', 'mixed')),
    image_filename VARCHAR(100),              -- Ảnh đã tách ra lưu riêng
    
    -- 🖼️ IMAGE METADATA & OCR
    ocr_text TEXT,                            -- Text trích xuất từ ảnh
    ocr_confidence DECIMAL(3,2),              -- Độ tin cậy OCR (0.00-1.00)
    image_metadata JSONB,                     -- {width, height, format, size, dominant_color}
    
    -- 🤖 AI PROCESSING
    extracted_data JSONB,                     -- Kết quả phân tích từ LLM
    extraction_status VARCHAR(20) DEFAULT 'pending' CHECK (extraction_status IN ('pending', 'processing', 'completed', 'failed')),
    ai_model_version VARCHAR(20),             -- 'gpt-4-vision', 'claude-3'
    
    -- 🔍 SEARCH OPTIMIZATION
    search_content TEXT GENERATED ALWAYS AS (
        title || ' ' || 
        COALESCE(clean_text_content, '') || ' ' || 
        COALESCE(ocr_text, '')
    ) STORED,
    embedding VECTOR(1536),                   -- Embedding từ combined content
    
    -- 📌 METADATA
    is_pinned BOOLEAN DEFAULT false,
    is_archived BOOLEAN DEFAULT false,
    created_utc TIMESTAMPTZ DEFAULT NOW(),
    updated_utc TIMESTAMPTZ DEFAULT NOW(),
    
    -- INDEXES
    INDEX idx_notes_user_created (user_id, created_utc DESC),
    INDEX idx_notes_user_updated (user_id, updated_utc DESC),
    INDEX idx_notes_pinned (user_id, is_pinned, updated_utc DESC),
    INDEX idx_notes_archived (user_id, is_archived, updated_utc DESC),
    INDEX idx_notes_search_content ON notes USING GIN (to_tsvector('simple', search_content)),
    INDEX idx_notes_embedding_ivfflat ON notes USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100),
    INDEX idx_notes_ocr_confidence (ocr_confidence) WHERE (ocr_text IS NOT NULL)
);

-- 4. BẢNG THẺ (Giữ nguyên)
CREATE TABLE tags (
    id BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(30) NOT NULL,
    color CHAR(7) DEFAULT '#3366FF',
    created_utc TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE (user_id, name),
    INDEX idx_tags_user (user_id)
);

-- 5. QUAN HỆ NOTE - TAG (Giữ nguyên)
CREATE TABLE note_tags (
    note_id BIGINT REFERENCES notes(id) ON DELETE CASCADE,
    tag_id BIGINT REFERENCES tags(id) ON DELETE CASCADE,
    created_utc TIMESTAMPTZ DEFAULT NOW(),
    
    PRIMARY KEY (note_id, tag_id),
    INDEX idx_note_tags_tag (tag_id)
);

-- 6. SỰ KIỆN & NHẮC NHỞ (Giữ nguyên)
CREATE TABLE note_events (
    id BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    note_id BIGINT NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    event_type VARCHAR(20) NOT NULL CHECK (event_type IN ('reminder', 'deadline', 'follow_up')),
    event_utc TIMESTAMPTZ NOT NULL,
    is_triggered BOOLEAN DEFAULT false,
    created_utc TIMESTAMPTZ DEFAULT NOW(),
    
    INDEX idx_events_time (event_utc, is_triggered),
    INDEX idx_events_note (note_id)
);

-- 7. DỮ LIỆU TÀI CHÍNH (Giữ nguyên)
CREATE TABLE note_finance (
    note_id BIGINT PRIMARY KEY REFERENCES notes(id) ON DELETE CASCADE,
    amount DECIMAL(12,2) NOT NULL,
    currency CHAR(3) DEFAULT 'VND',
    category VARCHAR(20) NOT NULL,
    is_income BOOLEAN NOT NULL,
    transaction_date DATE NOT NULL,
    created_utc TIMESTAMPTZ DEFAULT NOW(),
    
    INDEX idx_finance_date (transaction_date DESC),
    INDEX idx_finance_category (category)
);

-- 8. LỊCH SỬ CHAT (Giữ nguyên)
CREATE TABLE chat_sessions (
    id BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    created_utc TIMESTAMPTZ DEFAULT NOW(),
    updated_utc TIMESTAMPTZ DEFAULT NOW(),
    is_archived BOOLEAN DEFAULT false,
    
    INDEX idx_chat_sessions_user (user_id, created_utc DESC)
);

CREATE TABLE chat_messages (
    id BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    session_id BIGINT NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    notes_used JSONB,
    token_count INTEGER,
    created_utc TIMESTAMPTZ DEFAULT NOW(),
    
    INDEX idx_chat_messages_session (session_id, created_utc)
);

-- 9. AI INSIGHTS (Giữ nguyên)
CREATE TABLE ai_insights (
    id BIGINT PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    note_id BIGINT REFERENCES notes(id) ON DELETE CASCADE,
    insight_type VARCHAR(20) NOT NULL CHECK (insight_type IN ('finance', 'reminder', 'summary', 'trend')),
    insight_data JSONB NOT NULL,
    created_utc TIMESTAMPTZ DEFAULT NOW(),
    expiry_utc TIMESTAMPTZ,
    
    INDEX idx_insights_user_type (user_id, insight_type, created_utc DESC),
    INDEX idx_insights_expiry (expiry_utc)
);