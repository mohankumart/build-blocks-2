#!/bin/bash

# Screenshot Endpoint Setup Script
# This script helps set up the screenshot endpoint dependencies

set -e  # Exit on error

echo "========================================"
echo "Screenshot Endpoint Setup"
echo "========================================"
echo ""

# Check if we're in the right directory
if [ ! -f "api.py" ]; then
    echo "❌ Error: This script must be run from the url_detection directory"
    exit 1
fi

# 1. Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install -r ../requirements.txt
echo "✅ Python dependencies installed"
echo ""

# 2. Check PostgreSQL
echo "🔍 Checking PostgreSQL..."
if command -v psql &> /dev/null; then
    echo "✅ PostgreSQL is installed"

    # Try to create database
    echo "📊 Creating database 'buildblocks' (if not exists)..."
    psql -U postgres -c "CREATE DATABASE buildblocks;" 2>/dev/null || echo "   Database may already exist"
    echo "✅ Database setup complete"
else
    echo "⚠️  PostgreSQL not found. Please install:"
    echo "   macOS: brew install postgresql@15"
    echo "   Ubuntu: sudo apt-get install postgresql"
fi
echo ""

# 3. Check Redis
echo "🔍 Checking Redis..."
if command -v redis-cli &> /dev/null; then
    echo "✅ Redis is installed"

    # Check if Redis is running
    if redis-cli ping &> /dev/null; then
        echo "✅ Redis is running"
    else
        echo "⚠️  Redis is not running. Starting Redis..."
        if [[ "$OSTYPE" == "darwin"* ]]; then
            brew services start redis
        elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
            sudo systemctl start redis
        fi
        echo "✅ Redis started"
    fi
else
    echo "⚠️  Redis not found. Please install:"
    echo "   macOS: brew install redis"
    echo "   Ubuntu: sudo apt-get install redis-server"
fi
echo ""

# 4. Test connections
echo "🧪 Testing connections..."

# Test PostgreSQL
if psql -U postgres -d buildblocks -c "SELECT 1;" &> /dev/null; then
    echo "✅ PostgreSQL connection successful"
else
    echo "⚠️  PostgreSQL connection failed"
fi

# Test Redis
if redis-cli ping &> /dev/null; then
    echo "✅ Redis connection successful"
else
    echo "⚠️  Redis connection failed"
fi
echo ""

# 5. Summary
echo "========================================"
echo "Setup Complete!"
echo "========================================"
echo ""
echo "Next steps:"
echo "1. Start the API:"
echo "   uvicorn api:app --reload --port 8002"
echo ""
echo "2. Test the endpoint:"
echo "   python test_screenshot.py"
echo ""
echo "3. Or use curl:"
echo '   curl -X POST "http://localhost:8002/screenshot" \'
echo '     -H "Content-Type: application/json" \'
echo '     -d '\''{"url": "https://example.com", "url_analysis_id": "test-001"}'\'
echo ""
echo "📖 See SCREENSHOT_README.md for detailed documentation"
echo "📋 See IMPLEMENTATION_SUMMARY.md for implementation details"
