#!/bin/bash
# CATS Setup Script
# Installs dependencies and verifies installation

set -e

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║   CATS Setup Script                                           ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

# Check Python version
echo "Checking Python version..."
python3 --version || { echo "❌ Python 3 not found"; exit 1; }
echo "✅ Python 3 found"
echo ""

# Check SUMO_HOME
echo "Checking SUMO installation..."
if [ -z "$SUMO_HOME" ]; then
    echo "⚠️  SUMO_HOME not set"
    echo "Please set SUMO_HOME environment variable:"
    echo "  export SUMO_HOME=/usr/share/sumo  # Linux"
    echo "  export SUMO_HOME=/usr/local/opt/sumo/share/sumo  # macOS"
    echo ""
    echo "Install SUMO:"
    echo "  Ubuntu: sudo apt-get install sumo sumo-tools"
    echo "  macOS:  brew install sumo"
    exit 1
else
    echo "✅ SUMO_HOME: $SUMO_HOME"
fi

# Check if SUMO exists
if command -v sumo &> /dev/null; then
    echo "✅ SUMO found: $(sumo --version | head -n 1)"
else
    echo "❌ SUMO not found in PATH"
    exit 1
fi
echo ""

# Create virtual environment
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "✅ Virtual environment already exists"
fi
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo "✅ Virtual environment activated"
echo ""

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip --quiet
echo "✅ pip upgraded"
echo ""

# Install dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt --quiet
echo "✅ Dependencies installed"
echo ""

# Create data directories
echo "Creating data directories..."
mkdir -p data/logs
mkdir -p data/metrics
echo "✅ Data directories created"
echo ""

# Verify installations
echo "Verifying installations..."

python3 -c "import traci; print('✅ TraCI OK')" || echo "❌ TraCI failed"
python3 -c "import zmq; print('✅ ZeroMQ OK')" || echo "❌ ZeroMQ failed"
python3 -c "import pygame; print('✅ Pygame OK')" || echo "❌ Pygame failed"
python3 -c "import cryptography; print('✅ Cryptography OK')" || echo "❌ Cryptography failed"
python3 -c "import yaml; print('✅ PyYAML OK')" || echo "❌ PyYAML failed"

echo ""
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║   Setup Complete!                                             ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""
echo "To run the simulation:"
echo "  1. Activate virtual environment: source venv/bin/activate"
echo "  2. Run simulation: python main.py"
echo ""
echo "To run tests:"
echo "  pytest tests/ -v"
echo ""

