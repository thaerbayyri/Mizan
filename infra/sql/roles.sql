-- Least-privilege PostgreSQL roles for Flow Guard. Owner: SEC-3.
-- Superuser retains full privileges (needed to simulate tampering in Scenario 12).
-- Passwords are set via infra/sql/03-passwords.sh from environment variables.

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'bank_app') THEN
        CREATE ROLE bank_app LOGIN;
    ELSE
        ALTER ROLE bank_app WITH LOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'guard_app') THEN
        CREATE ROLE guard_app LOGIN;
    ELSE
        ALTER ROLE guard_app WITH LOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'dashboard_ro') THEN
        CREATE ROLE dashboard_ro LOGIN;
    ELSE
        ALTER ROLE dashboard_ro WITH LOGIN;
    END IF;
END;
$$;

REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO bank_app, guard_app, dashboard_ro;

-- bank_app: read/write on operational bank tables, read employees (NO write on audit_log)
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE accounts, beneficiaries, events, ledger TO bank_app;
GRANT SELECT ON TABLE employees TO bank_app;
GRANT USAGE, SELECT ON SEQUENCE ledger_id_seq TO bank_app;

-- guard_app: append/read-only on audit_log; read/write on review_queue; read on events/beneficiaries/employees
GRANT SELECT, INSERT ON TABLE audit_log TO guard_app;
GRANT USAGE, SELECT ON SEQUENCE audit_log_id_seq TO guard_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE review_queue TO guard_app;
GRANT USAGE, SELECT ON SEQUENCE review_queue_id_seq TO guard_app;
GRANT SELECT ON TABLE events, beneficiaries, employees TO guard_app;

-- dashboard_ro: read-only across all tables in public
GRANT SELECT ON ALL TABLES IN SCHEMA public TO dashboard_ro;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO dashboard_ro;
