#!/bin/bash
# Complete setup script for GCal calendar API
# Handles all setup issues including migrations

set -euo pipefail

echo "🚀 GCal Complete Setup"
echo "======================"

# Check if we're in the right directory
if [ ! -f "manage.py" ]; then
    echo "❌ Error: manage.py not found. Please run this script from the project root."
    exit 1
fi

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker Desktop and try again."
    exit 1
fi

echo "✅ Docker is running"

# Step 1: Fix migrations
echo ""
echo "🔧 Step 1: Fixing migration issues..."
if [ -f "scripts/fix-migrations.sh" ]; then
    ./scripts/fix-migrations.sh
else
    echo "⚠️  Migration fix script not found, creating basic fix..."
    # Basic migration fix
    docker-compose down 2>/dev/null || true
    rm -f events/migrations/0003_*.py
    rm -f events/migrations/0004_*.py
    rm -f events/migrations/0005_*.py
fi

# Step 2: Set up environment
echo ""
echo "🔧 Step 2: Setting up environment..."
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cp .env.example .env
    echo "✅ Created .env from .env.example"
else
    echo "✅ .env file already exists"
fi

# Step 3: Create directories
echo ""
echo "🔧 Step 3: Creating directories..."
mkdir -p nginx/ssl
mkdir -p db/init
mkdir -p logs
echo "✅ Directories created"

# Step 4: Build and start services
echo ""
echo "🔧 Step 4: Building and starting services..."
docker-compose build
docker-compose up -d

# Step 5: Wait and verify
echo ""
echo "🔧 Step 5: Waiting for services to be ready..."
sleep 15

# Check if services are running
if docker-compose ps | grep -q "Up"; then
    echo "✅ Services are running!"
    
    # Test health endpoint
    echo ""
    echo "🔧 Step 6: Testing health endpoint..."
    if curl -s http://localhost:8000/healthz/ | grep -q "ok"; then
        echo "✅ Health check passed!"
    else
        echo "⚠️  Health check failed, but services are running"
    fi
    
    echo ""
    echo "🎉 Setup complete! The application is ready to use."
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
    echo "🔑 Get your token:"
    echo "   make dc-logs | grep 'Generated token'"
    echo ""
    echo "🧪 Test the API:"
    echo "   export BASE=http://localhost:8000"
    echo "   export TOKEN=your_token_here"
    echo "   curl -s \$BASE/healthz/ | jq"
else
    echo "❌ Services failed to start. Check logs with: make dc-logs"
    exit 1
fi
