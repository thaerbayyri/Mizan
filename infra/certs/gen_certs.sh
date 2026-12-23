#!/usr/bin/env bash
# Generate a local EC P-256 CA, empty CRL, and per-service mTLS certificates using OpenSSL only.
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
CA_DAYS=825
LEAF_DAYS=90
FORCE=0

if [[ "${1:-}" == "--force" ]]; then
    FORCE=1
elif [[ $# -gt 0 ]]; then
    echo "Usage: $0 [--force]" >&2
    exit 1
fi

SERVER_SERVICES=(
    guard_nginx
    signer_nginx
    signer_gateway
)

CLIENT_SERVICES=(
    payments_svc
    approvals_svc
    limits_svc
    payroll_svc
    guard
    dashboard
)

mkdir -p "${CERTS_DIR}"

CA_KEY="${CERTS_DIR}/ca.key"
CA_CRT="${CERTS_DIR}/ca.crt"
CA_CRL="${CERTS_DIR}/ca.crl"

if [[ "${FORCE}" -eq 1 || ! -f "${CA_KEY}" || ! -f "${CA_CRT}" ]]; then
    echo "Generating local CA (EC P-256, ${CA_DAYS} days)..."
    openssl ecparam -name prime256v1 -genkey -noout -out "${CA_KEY}"
    chmod 600 "${CA_KEY}"
    CA_EXT="${CERTS_DIR}/ca.ext"
    cat > "${CA_EXT}" <<EOF
[v3_ca]
basicConstraints=critical,CA:TRUE
keyUsage=critical,keyCertSign,cRLSign
subjectKeyIdentifier=hash
EOF
    MSYS_NO_PATHCONV=1 openssl req -x509 -new -nodes -key "${CA_KEY}" -sha256 -days "${CA_DAYS}" \
        -subj "/CN=flow-guard-local-ca" \
        -extensions v3_ca -config <(cat /etc/ssl/openssl.cnf 2>/dev/null || printf "[req]\ndistinguished_name=dn\n[dn]\n"; cat "${CA_EXT}") \
        -out "${CA_CRT}" 2>/dev/null || \
    MSYS_NO_PATHCONV=1 openssl req -x509 -new -nodes -key "${CA_KEY}" -sha256 -days "${CA_DAYS}" \
        -subj "/CN=flow-guard-local-ca" \
        -addext "basicConstraints=critical,CA:TRUE" \
        -addext "keyUsage=critical,keyCertSign,cRLSign" \
        -out "${CA_CRT}"
    rm -f "${CA_EXT}"
else
    echo "CA already exists at ${CA_CRT}; skipping (use --force to regenerate)."
fi

issue_cert() {
    local svc="$1"
    local eku="$2"
    local svc_key="${CERTS_DIR}/${svc}.key"
    local svc_csr="${CERTS_DIR}/${svc}.csr"
    local svc_crt="${CERTS_DIR}/${svc}.crt"
    local ext_file="${CERTS_DIR}/${svc}.ext"

    if [[ "${FORCE}" -eq 0 && -f "${svc_key}" && -f "${svc_crt}" ]]; then
        echo "Cert for ${svc} already exists; skipping."
        chmod 600 "${svc_key}"
        return 0
    fi

    echo "Generating ${eku} cert for ${svc} (${LEAF_DAYS} days)..."
    openssl ecparam -name prime256v1 -genkey -noout -out "${svc_key}"
    chmod 600 "${svc_key}"

    MSYS_NO_PATHCONV=1 openssl req -new -key "${svc_key}" \
        -subj "/CN=${svc}" \
        -out "${svc_csr}"

    cat > "${ext_file}" <<EOF
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=${eku}
subjectAltName=DNS:${svc},DNS:localhost
EOF

    openssl x509 -req -in "${svc_csr}" \
        -CA "${CA_CRT}" -CAkey "${CA_KEY}" -CAcreateserial \
        -out "${svc_crt}" -days "${LEAF_DAYS}" -sha256 \
        -extfile "${ext_file}"

    rm -f "${svc_csr}" "${ext_file}"
    chmod 600 "${svc_key}"
}

for svc in "${SERVER_SERVICES[@]}"; do
    issue_cert "${svc}" "serverAuth"
done

for svc in "${CLIENT_SERVICES[@]}"; do
    issue_cert "${svc}" "clientAuth"
done

# Generate an empty CRL so nginx ssl_crl is active and supports immediate revocation.
if [[ "${FORCE}" -eq 1 || ! -f "${CA_CRL}" ]]; then
    echo "Generating empty CRL at ${CA_CRL}..."
    CRL_DIR="${CERTS_DIR}/.crl_tmp"
    mkdir -p "${CRL_DIR}"
    : > "${CRL_DIR}/index.txt"
    echo "01" > "${CRL_DIR}/crlnumber"
    cat > "${CRL_DIR}/openssl.cnf" <<EOF
[ca]
default_ca = CA_default
[CA_default]
database = ${CRL_DIR}/index.txt
crlnumber = ${CRL_DIR}/crlnumber
default_md = sha256
default_crl_days = 90
EOF
    openssl ca -config "${CRL_DIR}/openssl.cnf" -gencrl \
        -keyfile "${CA_KEY}" -cert "${CA_CRT}" \
        -out "${CA_CRL}"
    rm -rf "${CRL_DIR}"
fi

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
