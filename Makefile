# Local development helpers.
#   make dev        build + run with hot reload (foreground; Ctrl-C stops)
#   make dev-logs   follow logs
#   make dev-down   stop and remove containers + the built image (keeps the data volume)
#   make dev-reset  dev-down plus wipe settings and run history
COMPOSE_DEV = docker compose -f docker-compose.yml -f docker-compose.dev.yml

.PHONY: dev dev-logs dev-down dev-reset

dev:
	$(COMPOSE_DEV) up --build

dev-logs:
	$(COMPOSE_DEV) logs -f

dev-down:
	$(COMPOSE_DEV) down --remove-orphans --rmi local

dev-reset:
	$(COMPOSE_DEV) down --remove-orphans --rmi local -v
