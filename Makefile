.PHONY: up down restart logs test seed build shell

up:
	docker compose up --build -d

down:
	docker compose down

restart:
	docker compose restart

logs:
	docker compose logs -f

build:
	docker compose build

seed:
	docker exec fileflow-api-1 python seed_api_key.py

test:
	python -m pytest --tb=short -v

shell:
	docker exec -it fileflow-api-1 /bin/bash
