#!/bin/bash
# Clone the Kronos time-series model repository
set -e

echo "=== Cloning Kronos Repository ==="
mkdir -p vendor
cd vendor

if [ -d "kronos" ]; then
    echo "Kronos already cloned, pulling latest..."
    cd kronos
    git pull
else
    echo "Cloning Kronos from GitHub..."
    git clone https://github.com/shiyu-coder/Kronos.git kronos
    cd kronos
fi

echo "Installing Kronos requirements..."
pip install -r requirements.txt

echo "=== Kronos setup complete ==="
