-- ============================================================================
-- 拾词听写（SnapDictate）核心数据库建表脚本（PostgreSQL 16 主稿）
-- 原则：后端统一访问，前端不直连数据库；覆盖主键、外键、唯一约束与高频索引
-- ============================================================================

-- 1. 用户与角色表（RBAC）
CREATE TABLE IF NOT EXISTS users (
  id            SERIAL PRIMARY KEY,
  username      VARCHAR(32)  NOT NULL UNIQUE,
  display_name  VARCHAR(64)  NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role          VARCHAR(16)  NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
  created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 2. 内置精简离线词典与缓存表
CREATE TABLE IF NOT EXISTS dict_entries (
  id            SERIAL PRIMARY KEY,
  word          VARCHAR(64)  NOT NULL UNIQUE,
  phonetic_uk   VARCHAR(128) NOT NULL DEFAULT '',
  phonetic_us   VARCHAR(128) NOT NULL DEFAULT '',
  meaning_zh    TEXT         NOT NULL DEFAULT '',
  audio_uk_url  TEXT         NOT NULL DEFAULT '',
  audio_us_url  TEXT         NOT NULL DEFAULT '',
  source        VARCHAR(32)  NOT NULL DEFAULT 'builtin',
  updated_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 3. 词单 / 来源本表
CREATE TABLE IF NOT EXISTS wordbooks (
  id            SERIAL PRIMARY KEY,
  user_id       INTEGER      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title         VARCHAR(80)  NOT NULL,
  source_type   VARCHAR(16)  NOT NULL DEFAULT 'memo' CHECK (source_type IN ('photo', 'memo', 'manual', 'cloned')),
  description   VARCHAR(255) NOT NULL DEFAULT '',
  is_public     BOOLEAN      NOT NULL DEFAULT FALSE,
  created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (user_id, title)
);
CREATE INDEX IF NOT EXISTS idx_wordbooks_user_created ON wordbooks (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_wordbooks_public       ON wordbooks (is_public, created_at DESC);

-- 4. 生词条表（关联词单与个人复习调度）
CREATE TABLE IF NOT EXISTS word_items (
  id             SERIAL PRIMARY KEY,
  wordbook_id    INTEGER      NOT NULL REFERENCES wordbooks(id) ON DELETE CASCADE,
  user_id        INTEGER      NOT NULL REFERENCES users(id)     ON DELETE CASCADE,
  word           VARCHAR(64)  NOT NULL,
  phonetic       VARCHAR(128) NOT NULL DEFAULT '',
  meaning_zh     TEXT         NOT NULL DEFAULT '',
  user_note      VARCHAR(255) NOT NULL DEFAULT '',
  mastery_level  INTEGER      NOT NULL DEFAULT 0 CHECK (mastery_level BETWEEN 0 AND 5),
  wrong_count    INTEGER      NOT NULL DEFAULT 0,
  correct_count  INTEGER      NOT NULL DEFAULT 0,
  next_review_at DATE         NOT NULL DEFAULT CURRENT_DATE,
  created_at     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (wordbook_id, word)
);
CREATE INDEX IF NOT EXISTS idx_word_items_due   ON word_items (user_id, next_review_at);
CREATE INDEX IF NOT EXISTS idx_word_items_wrong ON word_items (user_id, wrong_count DESC);

-- 5. 听写场次表（不可变历史快照）
CREATE TABLE IF NOT EXISTS dictation_sessions (
  id              SERIAL PRIMARY KEY,
  user_id         INTEGER      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  wordbook_id     INTEGER      REFERENCES wordbooks(id)      ON DELETE SET NULL,
  wordbook_title  VARCHAR(80)  NOT NULL,
  mode            VARCHAR(16)  NOT NULL CHECK (mode IN ('typing', 'paper')),
  total_count     INTEGER      NOT NULL,
  correct_count   INTEGER      NOT NULL,
  accuracy        INTEGER      NOT NULL,
  duration_sec    INTEGER      NOT NULL DEFAULT 0,
  created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_sessions_user_created ON dictation_sessions (user_id, created_at DESC);

-- 6. 逐词听写明细表
CREATE TABLE IF NOT EXISTS dictation_records (
  id              SERIAL PRIMARY KEY,
  session_id      INTEGER      NOT NULL REFERENCES dictation_sessions(id) ON DELETE CASCADE,
  word_item_id    INTEGER      REFERENCES word_items(id)                  ON DELETE SET NULL,
  expected_word   VARCHAR(64)  NOT NULL,
  user_input      VARCHAR(64)  NOT NULL DEFAULT '',
  is_correct      BOOLEAN      NOT NULL,
  error_diff_json TEXT         NOT NULL DEFAULT '[]'
);
CREATE INDEX IF NOT EXISTS idx_records_session ON dictation_records (session_id);

-- 7. 导入识别与运维审计日志表
CREATE TABLE IF NOT EXISTS import_logs (
  id              SERIAL PRIMARY KEY,
  user_id         INTEGER      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  username        VARCHAR(32)  NOT NULL,
  import_type     VARCHAR(24)  NOT NULL,
  engine_name     VARCHAR(64)  NOT NULL,
  extracted_count INTEGER      NOT NULL DEFAULT 0,
  matched_count   INTEGER      NOT NULL DEFAULT 0,
  latency_ms      INTEGER      NOT NULL DEFAULT 0,
  status          VARCHAR(24)  NOT NULL DEFAULT 'success',
  error_message   TEXT         NOT NULL DEFAULT '',
  created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_import_logs_created ON import_logs (created_at DESC);
