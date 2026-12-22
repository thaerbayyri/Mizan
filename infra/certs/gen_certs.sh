#!/usr/bin/env bash
# Generate a local EC P-256 CA and per-service mTLS certificates using OpenSSL only.
# Owner: SEC-1. See docs/SPEC.md §5.3 and P0-C.
#
# Usage:
#   bash infra/certs/gen_certs.sh [--force]
#
# Environment overrides:
#   CERTS_DIR  Output directory (default: <repo>/infra/secrets/certs)

set -euo pipefail

# Resolve SCRIPT_DIR/REPO_ROOT using native Windows paths on Git Bash so openssl.exe understands them.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
CERTS_DIR="${CERTS_DIR:-${REPO_ROOT}/infra/secrets/certs}"
if command -v cygpath >/dev/null 2>&1; then
    CERTS_DIR="$(cygpath -m "${CERTS_DIR}")"
fi
DAYS=825
FORCE=0

if [[ "${1:-}" == "--force" ]]; then
    FORCE=1
elif [[ $# -gt 0 ]]; then
    echo "Usage: $0 [--force]" >&2
    exit 1
fi

SERVICES=(
    payments_svc
    approvals_svc
    limits_svc
    payroll_svc
    guard
    signer_gateway
    guard_nginx
    signer_nginx
    dashboard
)

mkdir -p "${CERTS_DIR}"

CA_KEY="${CERTS_DIR}/ca.key"
CA_CRT="${CERTS_DIR}/ca.crt"

if [[ "${FORCE}" -eq 1 || ! -f "${CA_KEY}" || ! -f "${CA_CRT}" ]]; then
    echo "Generating local CA (EC P-256, ${DAYS} days)..."
    openssl ecparam -name prime256v1 -genkey -noout -out "${CA_KEY}"
    chmod 600 "${CA_KEY}"
    MSYS_NO_PATHCONV=1 openssl req -x509 -new -nodes -key "${CA_KEY}" -sha256 -days "${DAYS}" \
        -subj "/CN=flow-guard-local-ca" \
        -out "${CA_CRT}"
else
    echo "CA already exists at ${CA_CRT}; skipping (use --force to regenerate)."
fi

for svc in "${SERVICES[@]}"; do
    svc_key="${CERTS_DIR}/${svc}.key"
    svc_csr="${CERTS_DIR}/${svc}.csr"
    svc_crt="${CERTS_DIR}/${svc}.crt"
    ext_file="${CERTS_DIR}/${svc}.ext"

    if [[ "${FORCE}" -eq 0 && -f "${svc_key}" && -f "${svc_crt}" ]]; then
        echo "Cert for ${svc} already exists; skipping."
        chmod 600 "${svc_key}"
        continue
    fi

    echo "Generating cert for ${svc}..."
    openssl ecparam -name prime256v1 -genkey -noout -out "${svc_key}"
    chmod 600 "${svc_key}"

    MSYS_NO_PATHCONV=1 openssl req -new -key "${svc_key}" \
        -subj "/CN=${svc}" \
        -out "${svc_csr}"

    cat > "${ext_file}" <<EOF
basicConstraints=CA:FALSE
keyUsage=digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth,clientAuth
subjectAltName=DNS:${svc},DNS:localhost
EOF

    openssl x509 -req -in "${svc_csr}" \
        -CA "${CA_CRT}" -CAkey "${CA_KEY}" -CAcreateserial \
        -out "${svc_crt}" -days "${DAYS}" -sha256 \
        -extfile "${ext_file}"

    rm -f "${svc_csr}" "${ext_file}"
    chmod 600 "${svc_key}"
done

# =============================================================================
# INTENTIONAL FOR ATTACK SIMULATION / HACKATHON DEMO ONLY:
# Copy payments_svc's private key and client certificate into stolen/ to
# simulate stolen credentials for the rogue container (Scenario 1).
# NEVER do this in any real environment. infra/secrets/ is gitignored.
# =============================================================================
STOLEN_DIR="${CERTS_DIR}/stolen"
mkdir -p "${STOLEN_DIR}"
if [[ "${FORCE}" -eq 1 || ! -f "${STOLEN_DIR}/payments_svc.key" || ! -f "${STOLEN_DIR}/payments_svc.crt" ]]; then
    cp "${CERTS_DIR}/payments_svc.key" "${STOLEN_DIR}/payments_svc.key"
    cp "${CERTS_DIR}/payments_svc.crt" "${STOLEN_DIR}/payments_svc.crt"
    chmod 600 "${STOLEN_DIR}/payments_svc.key"
fi

echo "Done. Certificates written to ${CERTS_DIR}"
