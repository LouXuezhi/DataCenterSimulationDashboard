#!/bin/bash
# Cleanup script for Docker environment
# Use before rebuilding to prevent conflicts

set -e

echo "🧹 Docker Environment Cleanup"
echo "============================"

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Stop and remove containers
echo "1. Stopping containers..."
if command_exists docker-compose && docker-compose ps | grep -q "Up\|running"; then
    docker-compose down
    echo "   ✅ Containers stopped"
else
    echo "   ℹ️  No running containers found"
fi

# Wait for cleanup
sleep 2

# Check and free port (use env var or default)
DASHBOARD_PORT=${DASHBOARD_PORT:-8501}
echo "2. Checking port $DASHBOARD_PORT..."
if lsof -i :$DASHBOARD_PORT > /dev/null 2>&1; then
    echo "   ⚠️  Port $DASHBOARD_PORT is in use. Attempting to free it..."
    # Kill process using port
    lsof -ti :$DASHBOARD_PORT | xargs kill -9 2>/dev/null || true
    sleep 2
    if lsof -i :$DASHBOARD_PORT > /dev/null 2>&1; then
        echo "   ❌ Could not free port $DASHBOARD_PORT automatically"
        echo "   Please run: sudo lsof -ti :$DASHBOARD_PORT | xargs kill -9"
    else
        echo "   ✅ Port $DASHBOARD_PORT freed"
    fi
else
    echo "   ✅ Port $DASHBOARD_PORT is available"
fi

# Clean up unused images (optional)
echo "3. Cleaning unused Docker images (optional)..."
read -p "   Clean unused Docker images? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    docker image prune -f
    echo "   ✅ Unused images cleaned"
else
    echo "   ℹ️  Skipped image cleanup"
fi

# Clean up system (optional)
echo "4. Docker system cleanup (optional)..."
read -p "   Run full Docker system cleanup? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    docker system prune -f
    echo "   ✅ System cleaned"
else
    echo "   ℹ️  Skipped system cleanup"
fi

# Clean logs
echo "5. Cleaning logs..."
if [ -d "logs" ]; then
    rm -rf logs/*
    echo "   ✅ Logs cleaned"
else
    echo "   ℹ️  No logs directory found"
fi

echo ""
echo "✅ Cleanup completed!"
echo ""
echo "🚀 Ready for rebuild: ./build.sh --demo"
