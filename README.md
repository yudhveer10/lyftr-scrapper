# Lyftr AI Universal Scraper

A full-stack web scraper built with FastAPI and Playwright that handles both static and dynamic (JS-heavy) websites.

## Setup & Run

The project includes a `run.sh` script that handles virtual environment creation, dependency installation, and server startup.

**Prerequisites:**
- Python 3.10+
- Chrome/Chromium (installed automatically by Playwright)

**How to Run:**
```bash
chmod +x run.sh
./run.sh


This will start the server at http://localhost:8000.

Features
Smart Fallback: Tries fast static scraping first; falls back to full browser automation (Playwright) if necessary.

Interaction: Handles infinite scrolling (depth 3) and "Load More" buttons.

Frontend: Clean UI to visualize results and download JSON.

Tested URLs
https://example.com

Type: Static

Result: Instant scraping via httpx.

https://vercel.com/

Type: Dynamic (React/Next.js)

Result: Triggers Playwright fallback; extracts content from complex sections.

https://news.ycombinator.com/

Type: Pagination/List

Result: successfully parses list items.

### **Final Check**

Your project folder should now look like this:
```text
lyftr-scraper/
├── templates/
│   └── index.html
├── main.py
├── scraper.py
├── run.sh
├── requirements.txt
├── README.md
├── design_notes.md
└── capabilities.json