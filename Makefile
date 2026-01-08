# =============================================================================
# TON Tutorial Generator - Makefile
# =============================================================================

.PHONY: help build up down logs shell test clean generate grpc-ui

# Default target
help:
	@echo ""
	@echo "🎮 TON Tutorial Quest - Remote Game System"
	@echo "==========================================="
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "🚀 Quick Start:"
	@echo "  build      Build Docker images"
	@echo "  up         Start all services (API + Game + gRPC)"
	@echo "  down       Stop all services"
	@echo ""
	@echo "🎮 Game Commands:"
	@echo "  game       Open the game in browser"
	@echo "  play       Start game server standalone"
	@echo ""
	@echo "📚 API Commands:"
	@echo "  docs       Open Swagger UI in browser"
	@echo "  logs       View service logs"
	@echo "  shell      Open shell in API container"
	@echo ""
	@echo "🔧 Development:"
	@echo "  generate   Generate all tutorials via CLI"
	@echo "  analyze    Analyze the documentation plan"
	@echo "  grpc-ui    Start gRPC UI for testing"
	@echo "  clean      Remove containers and generated files"
	@echo "  proto      Regenerate protobuf files"
	@echo ""
	@echo "Quick Start:"
	@echo "  make build up game"
	@echo ""

# Build Docker images
build:
	@echo "🔨 Building Docker images..."
	docker-compose build

# Start services
up:
	@echo "🚀 Starting services..."
	docker-compose up -d api grpc
	@echo ""
	@echo "✅ Services started!"
	@echo ""
	@echo "🎮 Game:        http://localhost:3000/game"
	@echo "📚 Swagger UI:  http://localhost:3000/docs"
	@echo "📖 ReDoc:       http://localhost:3000/redoc"
	@echo "🔌 gRPC:        localhost:50051"
	@echo ""

# Open game in browser
game:
	@echo "🎮 Opening TON Tutorial Quest..."
	@open http://localhost:3000/game 2>/dev/null || xdg-open http://localhost:3000/game 2>/dev/null || echo "Open http://localhost:3000/game in your browser"

# Open docs in browser
docs:
	@echo "📚 Opening Swagger UI..."
	@open http://localhost:3000/docs 2>/dev/null || xdg-open http://localhost:3000/docs 2>/dev/null || echo "Open http://localhost:3000/docs in your browser"

# Start game server standalone
play:
	@echo "🎮 Starting Game Server..."
	docker-compose --profile game up -d game
	@echo "Game running at http://localhost:8001"

# Stop services
down:
	@echo "🛑 Stopping services..."
	docker-compose down

# View logs
logs:
	docker-compose logs -f

# Open shell in container
shell:
	docker-compose exec api /bin/bash

# Generate all tutorials via CLI
generate:
	@echo "📝 Generating tutorials..."
	docker-compose run --rm cli generate --plan /app/input/tonplan.txt --output /app/output
	@echo "✅ Tutorials generated in ./output/"

# Analyze the plan
analyze:
	@echo "📊 Analyzing plan..."
	docker-compose run --rm cli analyze --plan /app/input/tonplan.txt

# Start gRPC UI
grpc-ui:
	@echo "🔧 Starting gRPC UI..."
	docker-compose --profile debug up -d grpcui
	@echo ""
	@echo "🌐 gRPC UI: http://localhost:8080"
	@echo ""

# Clean up
clean:
	@echo "🧹 Cleaning up..."
	docker-compose down -v --rmi local
	rm -rf output/*
	@echo "✅ Cleaned!"

# Regenerate protobuf files
proto:
	@echo "🔄 Regenerating protobuf files..."
	python -m grpc_tools.protoc \
		-I./proto \
		--python_out=./app \
		--grpc_python_out=./app \
		./proto/tutorial.proto
	@echo "✅ Protobuf files regenerated!"

# Development mode with hot reload
dev:
	@echo "🔧 Starting in development mode..."
	docker-compose up api grpc

# Run tests
test:
	@echo "🧪 Running tests..."
	docker-compose run --rm api python -m pytest tests/ -v

# API health check
health:
	@curl -s http://localhost:3000/health | python -m json.tool

# Get stats
stats:
	@curl -s http://localhost:3000/stats | python -m json.tool

