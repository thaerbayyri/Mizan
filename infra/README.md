# `infra/` — Infrastructure, TLS, Keys, SQL, Redis ACLs & Docker Requirements

## Interface
- `certs/gen_certs.sh`: Generates EC P-256 CA (`CA:TRUE`, `keyCertSign,cRLSign`), empty `ca.crl`, and 90-day split-EKU (`serverAuth` vs `clientAuth`) leaf certs into `infra/secrets/certs/` (gitignored).
- `keys/gen_keys.py` & `keys/registry.json`: Generates Ed25519 keypairs (private keys in `infra/secrets/keys/`, public keys in `registry.json`).
- `nginx/{guard,signer}.conf`: mTLS reverse proxies with anchored CN regex, CRL verification, `limit_req`, and `X-Proxy-Secret` injection.
- `redis/{bank-users,guard-users}.acl`: Redis 7 ACLs disabling `default` user and isolating event bus from security state.
- `sql/{init.sql,roles.sql,03-passwords.sh}`: Schema (`balance_jod >= 0`, `audit_log` immutability triggers incl. `BEFORE TRUNCATE`) and least-privilege `LOGIN` roles (`bank_app`, `guard_app`, `dashboard_ro`).

## Invariants
- `infra/secrets/` is gitignored and never committed.
- Each container mounts only its own private key/cert as `:ro`.

## Side Effects
- `gen_certs.sh` and `gen_keys.py` write secret material under `infra/secrets/`.

## Verification
- `python -P -m pytest tests/unit/test_certs.py tests/unit/test_signing.py`
