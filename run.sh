#!/bin/bash
# Quick run script for video analysis

echo "🎥 Video Analysis Agent - Quick Run"
echo "===================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run setup.sh first."
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found. Copying from .env.example..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your API keys before running."
    exit 1
fi

# Run analysis
echo "🚀 Starting analysis..."
echo ""

python3 -m src.cli "$@"

echo ""
echo "✅ Done!"
