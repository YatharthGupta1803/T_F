#!/bin/bash
# Exit on error
set -e

echo "=========================================================="
echo "🚦 TrafficIQ — Bengaluru Traffic Police Command Centre"
echo "=========================================================="
echo ""

# Check Python version
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: python3 is not installed on this system."
    exit 1
fi

echo "📦 Checking and installing dependencies..."
pip3 install -r requirements.txt

echo "🌐 Starting server on http://127.0.0.1:5001..."
python3 app.py
