#!/bin/bash
# Advanced Docker Build Script with Mirror Selection
# Usage: ./build.sh [mirror] [options]

set -e

# Default values
MIRROR="tsinghua"
PYPI_MIRROR="tsinghua"
BUILDKIT=1
PARALLEL=""
NO_CACHE=""
DEMO_MODE=0

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        tsinghua|tuna)
            MIRROR="tsinghua"
            PYPI_MIRROR="tsinghua"
            shift
            ;;
        ustc)
            MIRROR="ustc"
            PYPI_MIRROR="ustc"
            shift
            ;;
        sjtu)
            MIRROR="sjtu"
            PYPI_MIRROR="sjtu"
            shift
            ;;
        official)
            MIRROR="official"
            PYPI_MIRROR="official"
            shift
            ;;
        --pypi-tsinghua)
            PYPI_MIRROR="tsinghua"
            shift
            ;;
        --pypi-ustc)
            PYPI_MIRROR="ustc"
            shift
            ;;
        --pypi-official)
            PYPI_MIRROR="official"
            shift
            ;;
        --no-buildkit)
            BUILDKIT=0
            shift
            ;;
        --no-cache)
            NO_CACHE="--no-cache"
            shift
            ;;
        --parallel)
            PARALLEL="--parallel"
            shift
            ;;
        --demo)
            DEMO_MODE=1
            shift
            ;;
        -h|--help)
            echo "Usage: $0 [mirror] [options]"
            echo ""
            echo "Mirrors:"
            echo "  tsinghua|tuna  - Tsinghua University (default)"
            echo "  ustc           - University of Science and Technology of China"
            echo "  sjtu           - Shanghai Jiao Tong University"
            echo "  official       - Official Debian mirrors"
            echo ""
            echo "PyPI Mirrors:"
            echo "  --pypi-tsinghua  - Use Tsinghua PyPI mirror"
            echo "  --pypi-ustc      - Use USTC PyPI mirror"
            echo "  --pypi-official  - Use official PyPI"
            echo ""
            echo "Options:"
            echo "  --no-buildkit    - Disable Docker BuildKit"
            echo "  --no-cache       - Build without cache"
            echo "  --parallel       - Build in parallel"
            echo "  --demo           - Complete demo mode (build + run + check)"
            echo "  -h, --help       - Show this help"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use -h or --help for usage information"
            exit 1
            ;;
    esac
done

echo "🏗️  Building Docker image with $MIRROR mirror"

# Set BuildKit
if [ "$BUILDKIT" = "1" ]; then
    export DOCKER_BUILDKIT=1
    echo "✅ BuildKit enabled"
else
    echo "⚠️  BuildKit disabled"
fi

# Create temporary Dockerfile based on selection
TEMP_DOCKERFILE="Dockerfile.temp"

# Copy base Dockerfile and modify for selected mirrors
cp Dockerfile.dashboard "$TEMP_DOCKERFILE"

# Update apt mirror
case $MIRROR in
    tsinghua)
        sed -i.bak 's/mirrors\.tuna\.tsinghua\.edu\.cn/mirrors.tuna.tsinghua.edu.cn/g' "$TEMP_DOCKERFILE" && rm -f "$TEMP_DOCKERFILE.bak"
        ;;
    ustc)
        sed -i.bak 's/mirrors\.tuna\.tsinghua\.edu\.cn/mirrors.ustc.edu.cn/g' "$TEMP_DOCKERFILE" && rm -f "$TEMP_DOCKERFILE.bak"
        ;;
    sjtu)
        sed -i.bak 's/mirrors\.tuna\.tsinghua\.edu\.cn/mirror.sjtu.edu.cn/g' "$TEMP_DOCKERFILE" && rm -f "$TEMP_DOCKERFILE.bak"
        ;;
    official)
        sed -i.bak 's/mirrors\.tuna\.tsinghua\.edu\.cn/deb.debian.org/g' "$TEMP_DOCKERFILE" && rm -f "$TEMP_DOCKERFILE.bak"
        ;;
esac

# Update PyPI mirror
case $PYPI_MIRROR in
    tsinghua)
        sed -i.bak 's|pypi\.tuna\.tsinghua\.edu\.cn|pypi.tuna.tsinghua.edu.cn|g' "$TEMP_DOCKERFILE" && rm -f "$TEMP_DOCKERFILE.bak"
        ;;
    ustc)
        sed -i.bak 's|pypi\.tuna\.tsinghua\.edu\.cn|mirrors.ustc.edu.cn|g' "$TEMP_DOCKERFILE" && rm -f "$TEMP_DOCKERFILE.bak"
        ;;
    official)
        # Remove PyPI mirror, use official
        sed -i.bak 's| -i https://pypi\.tuna\.tsinghua\.edu\.cn/simple||g' "$TEMP_DOCKERFILE" && rm -f "$TEMP_DOCKERFILE.bak"
        ;;
esac

# Build with selected options
echo "🔨 Building with apt mirror: $MIRROR, PyPI mirror: $PYPI_MIRROR"
DOCKER_BUILDKIT=$BUILDKIT docker-compose build $PARALLEL $NO_CACHE

# Cleanup
rm -f "$TEMP_DOCKERFILE"

echo "✅ Build completed!"

# Demo mode: build + run + check
if [ "$DEMO_MODE" = "1" ]; then
    echo ""
    echo "🚀 Starting demo mode..."

    # Check and cleanup previous instances
    echo "🧹 Checking for previous instances..."

    # Stop any existing containers
    if docker-compose ps | grep -q "Up"; then
        echo "⚠️  Stopping previous containers..."
        docker-compose down
        sleep 2
    fi

    # Check if port is still in use (use env var or default)
    DASHBOARD_PORT=${DASHBOARD_PORT:-8501}
    if lsof -i :$DASHBOARD_PORT > /dev/null 2>&1; then
        echo "⚠️  Port $DASHBOARD_PORT is still in use, waiting..."
        sleep 5
        if lsof -i :$DASHBOARD_PORT > /dev/null 2>&1; then
            echo "❌ Port $DASHBOARD_PORT still occupied. Please run: docker-compose down"
            exit 1
        fi
    fi

    # Check environment
    if [ ! -f "./.env" ]; then
        echo "❌ .env file not found!"
        echo "Please copy env.example to .env and set your QWEN_API_KEY"
        echo "cp env.example .env"
        exit 1
    fi

    if ! grep -q "QWEN_API_KEY=." ./.env; then
        echo "❌ QWEN_API_KEY not set in .env file!"
        echo "Please edit .env and set your Qwen API key"
        exit 1
    fi

    echo "✅ Environment configuration found"
    echo "✅ Previous instances cleaned up"

    # Start services
    echo "🚀 Starting dashboard..."
    docker-compose up -d

    # Wait for service to be ready
    echo "⏳ Waiting for dashboard to be ready..."
    sleep 10

    # Check if service is running
    DASHBOARD_PORT=${DASHBOARD_PORT:-8501}
    if curl -f http://localhost:$DASHBOARD_PORT > /dev/null 2>&1; then
        echo "✅ Dashboard is running!"
        echo ""
        echo "🌐 Open your browser and go to: http://localhost:$DASHBOARD_PORT"
        echo ""
        echo "🛑 To stop the dashboard, run: docker-compose down"
        echo "📋 To view logs: docker-compose logs -f"
        echo ""
        echo "🎯 Demo ready! Click '开始仿真' to start the simulation."
        echo ""
        echo "💡 Tip: If you encounter issues, try: docker-compose down && docker system prune -f"
    else
        echo "❌ Dashboard failed to start properly"
        echo "Check logs with: docker-compose logs"
        echo ""
        echo "🔧 Troubleshooting:"
        echo "   1. Check port conflicts: lsof -i :8501"
        echo "   2. Clean up: docker-compose down && docker system prune -f"
        echo "   3. Rebuild without cache: ./build.sh --demo --no-cache"
        exit 1
    fi
else
    DASHBOARD_PORT=${DASHBOARD_PORT:-8501}
    echo ""
    echo "🚀 To run the dashboard:"
    echo "   docker-compose up -d"
    echo "   open http://localhost:$DASHBOARD_PORT"
fi
