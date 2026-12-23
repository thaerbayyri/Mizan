-- Database schema for Flow Guard (PostgreSQL 16). Owner: SEC-3.
-- See docs/SPEC.md §5.9 and P0-E.

CREATE TABLE IF NOT EXISTS accounts (
    id              TEXT PRIMARY KEY,
    kind            TEXT NOT NULL CHECK (kind IN ('individual', 'company')),
    daily_limit_jod NUMERIC(18, 3) NOT NULL CHECK (daily_limit_jod >= 0),
    balance_jod     NUMERIC(18, 3) NOT NULL CHECK (balance_jod >= 0)
);

CREATE TABLE IF NOT EXISTS beneficiaries (
    id          TEXT PRIMARY KEY,
    iban        TEXT NOT NULL CHECK (iban ~ '^JO[0-9]{2}[A-Z]{4}[0-9]{22}$'),
    first_seen  TIMESTAMPTZ NOT NULL,
    is_attacker BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS employees (
    id   TEXT PRIMARY KEY,
    role TEXT NOT NULL CHECK (role IN ('maker', 'checker', 'reviewer', 'operator'))
);

CREATE TABLE IF NOT EXISTS events (
    event_id       UUID PRIMARY KEY,
    payment_id     UUID NOT NULL,
    type           TEXT NOT NULL,
    service_id     TEXT NOT NULL,
    actor_id       TEXT,
    op_type        TEXT,
    channel        TEXT,
    amount_jod     NUMERIC(18, 3),
    beneficiary_id TEXT,
    account_id     TEXT,
    ts             TIMESTAMPTZ NOT NULL,
    payload        JSONB,
    sig            TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_events_payment_id_ts ON events (payment_id, ts);

CREATE TABLE IF NOT EXISTS ledger (
    id                 BIGSERIAL PRIMARY KEY,
    payment_id         UUID UNIQUE NOT NULL,
    debit_account      TEXT,
    credit_beneficiary TEXT,
    amount_jod         NUMERIC(18, 3) CHECK (amount_jod > 0),
    channel            TEXT,
    signed_at          TIMESTAMPTZ,
    mode               TEXT CHECK (mode IN ('legacy', 'guarded'))
);

CREATE TABLE IF NOT EXISTS audit_log (
    id           BIGSERIAL PRIMARY KEY,
    ts           TIMESTAMPTZ NOT NULL,
    payment_id   UUID,
    decision     TEXT CHECK (
        decision IN ('ALLOW', 'HOLD', 'BLOCK', 'FREEZE', 'BREAKER_RESET', 'REVIEW')
    ),
    reason_codes JSONB NOT NULL,
    request      JSONB NOT NULL,
    prev_hash    CHAR(64) NOT NULL,
    hash         CHAR(64) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS review_queue (
    id           BIGSERIAL PRIMARY KEY,
    payment_id   UUID NOT NULL,
    reason_codes JSONB,
    status       TEXT NOT NULL DEFAULT 'pending' CHECK (
        status IN ('pending', 'approved', 'rejected')
    ),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reviewers    JSONB NOT NULL DEFAULT '[]'::jsonb
);

CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'audit_log is append-only; % is not allowed', TG_OP;
END;
$$;

DROP TRIGGER IF EXISTS trg_audit_log_immutable ON audit_log;
CREATE TRIGGER trg_audit_log_immutable
    BEFORE UPDATE OR DELETE ON audit_log
    FOR EACH ROW
    EXECUTE FUNCTION prevent_audit_log_mutation();

DROP TRIGGER IF EXISTS trg_audit_log_no_truncate ON audit_log;
CREATE TRIGGER trg_audit_log_no_truncate
    BEFORE TRUNCATE ON audit_log
    FOR EACH STATEMENT
    EXECUTE FUNCTION prevent_audit_log_mutation();
