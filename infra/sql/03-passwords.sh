#!/usr/bin/env bash
set -euo pipefail

# Apply env-injected passwords to least-privilege LOGIN roles on DB initialization.
psql -v ON_ERROR_STOP=1 --username "${POSTGRES_USER}" --dbname "${POSTGRES_DB}" <<-EOSQL
    ALTER ROLE bank_app WITH LOGIN PASSWORD '${BANK_DB_PASSWORD:-bank-local-dev}';
    ALTER ROLE guard_app WITH LOGIN PASSWORD '${GUARD_DB_PASSWORD:-guard-local-dev}';
    ALTER ROLE dashboard_ro WITH LOGIN PASSWORD '${DASHBOARD_DB_PASSWORD:-dash-local-dev}';
EOSQL
