# NetMind AI — Automation Make Shortcuts

.PHONY: build up down logs shell-api shell-db test-backend test-frontend clean

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

logs:
	docker-compose logs -f

shell-api:
	docker-compose exec api sh

shell-db:
	docker-compose exec postgres psql -U netmind -d netmind_ai

test-backend:
	cd backend && pytest tests/ -v

test-frontend:
	cd frontend && npm run build && npm run lint

clean:
	docker-compose down -v
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".next" -exec rm -rf {} +
	find . -type d -name "node_modules" -exec rm -rf {} +
