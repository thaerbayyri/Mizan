.PHONY: setup up down logs test test-int lint fmt train sim baseline guarded demo bench report verify-audit

setup:
	mkdir -p infra/secrets
	@if [ -f infra/certs/gen_certs.sh ]; then sh infra/certs/gen_certs.sh; fi
	@if grep -q "def " infra/keys/gen_keys.py; then python infra/keys/gen_keys.py; fi

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

test:
	pytest -m "not integration"

test-int:
	pytest -m integration

lint:
	ruff check . && ruff format --check .

fmt:
	ruff check --fix . && ruff format .

train:
	@echo "not implemented yet (owner: AI-3)"; exit 1

sim:
	@echo "not implemented yet (owner: AI-1)"; exit 1

baseline:
	@echo "not implemented yet (owner: SEC-4)"; exit 1

guarded:
	@echo "not implemented yet (owner: SEC-4)"; exit 1

demo:
	@echo "not implemented yet (owner: SEC-4)"; exit 1

bench:
	@echo "not implemented yet (owner: SEC-3)"; exit 1

report:
	@echo "not implemented yet (owner: SEC-4)"; exit 1

verify-audit:
	@echo "not implemented yet (owner: SEC-3)"; exit 1
