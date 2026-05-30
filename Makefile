.PHONY: up down logs build shell clean

# Start the application (builds if needed)
up:
	docker compose up -d

# Stop the application
down:
	docker compose down

# View logs (follow mode)
logs:
	docker compose logs -f

# Rebuild the image
build:
	docker compose build

# Open a shell inside the running container
shell:
	docker compose exec bell-app /bin/bash

# Remove containers, volumes, and built images
clean:
	docker compose down -v --rmi local