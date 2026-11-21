.PHONY: setup build prefetch ps attack-up up down logs test test-int lint fmt train sim baseline guarded demo bench report verify-audit

setup:
	mkdir -p infra/secrets
	@if [ -f infra/certs/gen_certs.sh ]; then sh infra/certs/gen_certs.sh; fi
	@if grep -q "def " infra/keys/gen_keys.py; then python infra/keys/gen_keys.py; fi

env:
	@test -f .env || cp .env.example .env

build: env
	docker compose --profile attack build

prefetch: env
	docker compose --profile attack pull --ignore-buildable

up: env
	docker compose up -d --build

ps:
	docker compose --profile attack ps

attack-up: env
	docker compose --profile attack up -d --build rogue

down:
	docker compose --profile attack --profile sim down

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
