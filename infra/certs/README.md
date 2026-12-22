# Local mTLS Certificates (`infra/certs`)

Generates a local EC P-256 Certificate Authority (CA) and per-service certificates for Flow Guard using OpenSSL only.

## How to run

```bash
bash infra/certs/gen_certs.sh
```

To regenerate and overwrite existing certificates:

```bash
bash infra/certs/gen_certs.sh --force
```

To write certificates to another directory (used by unit tests):

```bash
CERTS_DIR=/tmp/fg-certs bash infra/certs/gen_certs.sh
```

> **Windows note:** Run using Git Bash or WSL with `openssl` installed.

## Inspecting a certificate

```bash
openssl x509 -in infra/secrets/certs/payments_svc.crt -noout -subject -dates -ext subjectAltName,extendedKeyUsage
openssl verify -CAfile infra/secrets/certs/ca.crt infra/secrets/certs/payments_svc.crt
```

## Security & container mounts

- All generated files live under `infra/secrets/certs/`, which is gitignored. Never commit private keys or certificates.
- Private keys are created with mode `600`.
- **Each container must mount only `ca.crt` and its own `<service_id>.crt` / `<service_id>.key` read-only.** Do not mount the whole `infra/secrets/certs/` directory into any service.
- `infra/secrets/certs/stolen/` intentionally contains a copy of `payments_svc.{key,crt}` to simulate stolen credentials for the `rogue` attack container (Scenario 1). Never use this pattern outside the demo.
