-- migrations/001_rbac.sql

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email       VARCHAR(255) UNIQUE NOT NULL,
    username    VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role        VARCHAR(50) NOT NULL CHECK (role IN ('maker', 'checker')),
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Casbin rule table (standard Casbin schema)
CREATE TABLE IF NOT EXISTS casbin_rule (
    id      BIGSERIAL PRIMARY KEY,
    ptype   VARCHAR(10) NOT NULL,
    v0      VARCHAR(256),
    v1      VARCHAR(256),
    v2      VARCHAR(256),
    v3      VARCHAR(256),
    v4      VARCHAR(256),
    v5      VARCHAR(256)
);

CREATE INDEX IF NOT EXISTS idx_casbin_rule_ptype ON casbin_rule(ptype);

-- Add workflow columns to existing templates table
-- Replace notification_templates_2 with actual table name if different
ALTER TABLE notification_templates_2
    ADD COLUMN IF NOT EXISTS status       VARCHAR(20) NOT NULL DEFAULT 'draft'
                                          CHECK (status IN ('draft','pending','approved','rejected')),
    ADD COLUMN IF NOT EXISTS submitted_by UUID REFERENCES users(id),
    ADD COLUMN IF NOT EXISTS reviewed_by  UUID REFERENCES users(id),
    ADD COLUMN IF NOT EXISTS review_note  TEXT;

-- Trigger to keep updated_at current on users
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
