#!/bin/bash
echo "--- eBay AutoPost Linux/macOS Setup ---"
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
echo "---------------------------------------"
echo "Setup complete! Run 'source venv/bin/activate' and then 'python3 src/main.py'"
