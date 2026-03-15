#!/bin/bash
# Run script for CATS simulation

echo "=========================================="
echo "CATS Simulation Runner"
echo "=========================================="
echo ""

# Check if SUMO is installed
if ! command -v sumo &> /dev/null; then
    echo "ERROR: SUMO not found in PATH"
    echo "Please install SUMO and add it to your PATH"
    echo "Download from: https://sumo.dlr.de/docs/Downloads.php"
    exit 1
fi

echo "✓ SUMO found: $(sumo --version | head -n 1)"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 not found"
    exit 1
fi

echo "✓ Python found: $(python3 --version)"
echo ""

# Check required packages
echo "Checking Python packages..."
python3 -c "import pandas, matplotlib" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "WARNING: Required packages not found"
    echo "Installing requirements..."
    pip3 install -r requirements.txt
fi

echo "✓ All dependencies satisfied"
echo ""

# Create directories if they don't exist
mkdir -p logs
mkdir -p plots

echo "Starting CATS simulation..."
echo "=========================================="
echo ""

# Run the simulation
python3 src/main.py

echo ""
echo "=========================================="
echo "Simulation complete!"
echo "Check logs/ and plots/ directories for results"
echo "=========================================="

