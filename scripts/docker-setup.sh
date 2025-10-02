#!/bin/bash
# Docker setup script for GCal calendar API
# Ensures consistent environment across all devices

set -euo pipefail

echo "🐳 GCal Docker Setup"
echo "===================="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker Desktop and try again."
    exit 1
fi

# Check if docker-compose is available
if ! command -v docker-compose > /dev/null 2>&1; then
    echo "❌ docker-compose is not installed. Please install Docker Compose."
    exit 1
fi

echo "✅ Docker is running"

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p nginx/ssl
mkdir -p db/init
mkdir -p logs

# Set up environment file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "✅ Created .env from .env.example"
else
    echo "✅ .env file already exists"
fi

# Fix migration issues
echo "🔧 Fixing migration issues..."
if [ -f "scripts/fix-migrations.sh" ]; then
    ./scripts/fix-migrations.sh
else
    echo "⚠️  Migration fix script not found, skipping..."
fi

# Build and start services
echo "🔨 Building Docker images..."
docker-compose build

echo "🚀 Starting services..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check if services are running
if docker-compose ps | grep -q "Up"; then
    echo "✅ Services are running!"
    echo ""
    echo "🌐 Application URLs:"
    echo "   API: http://localhost:8000"
    echo "   Health: http://localhost:8000/healthz/"
    echo "   Database: localhost:5432"
    echo ""
    echo "📋 Useful commands:"
    echo "   View logs: make dc-logs"
    echo "   Stop services: make dc-down"
    echo "   Access shell: make dc-shell"
    echo "   Run tests: make dc-test"
    echo ""
    echo "🎉 Setup complete! The application is ready to use."
else
    echo "❌ Services failed to start. Check logs with: make dc-logs"
    exit 1
fi
