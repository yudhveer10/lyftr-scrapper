#!/bin/bash

# 1. Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# 2. Activate virtual environment
source venv/bin/activate

# 3. Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# 4. Install Playwright browsers (Required for JS scraping)
echo "Installing Playwright browsers..."
playwright install chromium

# 5. Start the web server on localhost:8000
echo "Starting server on http://localhost:8000..."
uvicorn main:app --host 0.0.0.0 --port 8000 --reload