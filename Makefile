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
	python simulator/offline_generator.py --days 16 --seed 42
	python -m guard.anomaly.train_markov --data data/sim
	python -m guard.anomaly.train_iforest --data data/sim
	python -m guard.anomaly.baselines --data data/sim
	python -m guard.anomaly.train
	python -m guard.anomaly.evaluate

sim:
	python simulator/normal_day.py --seed 42

baseline:
	python scripts/run_baseline.py --duration 5 --rate 10 --seed 42

guarded:
	python scripts/run_guarded.py --duration 5 --rate 10 --seed 42

demo:
	python scripts/demo.py

bench:
	python scripts/bench.py

report:
	python scripts/report.py

verify-audit:
	python scripts/verify_audit.py
