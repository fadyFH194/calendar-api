#!/bin/bash
# Test script to verify Docker setup works correctly

set -euo pipefail

echo "🧪 Testing Docker Setup"
echo "======================="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker Desktop."
    exit 1
fi

echo "✅ Docker is running"

# Check if docker-compose is available
if ! command -v docker-compose > /dev/null 2>&1; then
    echo "❌ docker-compose is not installed."
    exit 1
fi

echo "✅ docker-compose is available"

# Build and start services
echo "🔨 Building and starting services..."
make dc-up

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 15

# Test health endpoint
echo "🏥 Testing health endpoint..."
if curl -f http://localhost:8000/healthz/ > /dev/null 2>&1; then
    echo "✅ Health endpoint is responding"
else
    echo "❌ Health endpoint is not responding"
    exit 1
fi

# Test API endpoint
echo "🔑 Testing API authentication..."
if curl -f http://localhost:8000/api/me/ > /dev/null 2>&1; then
    echo "❌ API should require authentication"
    exit 1
else
    echo "✅ API correctly requires authentication"
fi

# Test database connection
echo "🗄️ Testing database connection..."
if docker-compose exec -T db pg_isready -U gcal -d gcal > /dev/null 2>&1; then
    echo "✅ Database is ready"
else
    echo "❌ Database is not ready"
    exit 1
fi

# Test demo user exists
echo "👤 Testing demo user..."
if docker-compose exec -T web python manage.py shell -c "from django.contrib.auth import get_user_model; User = get_user_model(); print('Demo user exists:', User.objects.filter(email='demo@example.com').exists())" | grep -q "True"; then
    echo "✅ Demo user exists"
else
    echo "❌ Demo user does not exist"
    exit 1
fi

# Test sample events exist
echo "📅 Testing sample events..."
EVENT_COUNT=$(docker-compose exec -T web python manage.py shell -c "from events.models import Event; print(Event.objects.count())" | tr -d '\r\n')
if [ "$EVENT_COUNT" -gt 0 ]; then
    echo "✅ Sample events exist ($EVENT_COUNT events)"
else
    echo "❌ No sample events found"
    exit 1
fi

# Run tests
echo "🧪 Running tests..."
if make dc-test > /dev/null 2>&1; then
    echo "✅ All tests pass"
else
    echo "❌ Some tests failed"
    exit 1
fi

echo ""
echo "🎉 All tests passed! Docker setup is working correctly."
echo ""
echo "🌐 Application URLs:"
echo "   API: http://localhost:8000"
echo "   Health: http://localhost:8000/healthz/"
echo ""
echo "📋 Next steps:"
echo "   1. Get authentication token: make dc-logs | grep 'Generated token'"
echo "   2. Test API endpoints with curl"
echo "   3. View logs: make dc-logs"
echo "   4. Stop services: make dc-down"
