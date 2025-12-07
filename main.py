from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from datetime import datetime

# Import the smart scraper logic from scraper.py
# This function handles the Static -> Dynamic fallback strategy
from scraper import scrape_smart

app = FastAPI()

# Setup templates for Frontend (Stage 5 Requirement)
# Ensure you have a folder named 'templates' with 'index.html' inside
templates = Jinja2Templates(directory="templates")

# Define Request Model for POST /scrape
class ScrapeRequest(BaseModel):
    url: str

# ---------------------------------------------------------
# 1. Health Check (Stage 1)
# ---------------------------------------------------------
@app.get("/healthz")
async def health_check():
    """
    Returns the server status.
    [cite_start]Required by API Specification [cite: 43-48].
    """
    return {"status": "ok"}

# ---------------------------------------------------------
# 2. Frontend Entry Point (Stage 5)
# ---------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """
    Serves the simple UI.
    [cite_start]Required by Frontend Requirements [cite: 209-225].
    """
    try:
        return templates.TemplateResponse("index.html", {"request": request})
    except Exception as e:
        # Fallback if template is missing, useful for debugging
        return f"""
        <html>
            <head><title>Error</title></head>
            <body style="font-family: sans-serif; padding: 2rem;">
                <h1 style="color: red;">Template Error</h1>
                <p>Could not load <code>templates/index.html</code>.</p>
                <p><strong>Details:</strong> {e}</p>
                <p>Please create the templates folder and index.html file.</p>
            </body>
        </html>
        """

# ---------------------------------------------------------
# 3. Scrape Endpoint (Stage 2, 3, 4)
# ---------------------------------------------------------
@app.post("/scrape")
async def scrape_url(request: ScrapeRequest):
    """
    Accepts a URL and returns the structured JSON.
    [cite_start]Required by API Specification [cite: 49-60].
    """
    # [cite_start]1. Validate URL scheme (basic check) [cite: 57-58]
    if not (request.url.startswith("http://") or request.url.startswith("https://")):
         return {
            "result": {
                "url": request.url,
                "scrapedAt": datetime.utcnow().isoformat() + "Z",
                "meta": {},
                "sections": [],
                "errors": [{"message": "Invalid URL scheme. Must be http or https.", "phase": "validation"}]
            }
        }

    # 2. Call the smart scraper
    # This function (in scraper.py) handles the Static -> Dynamic fallback logic
    # satisfying Requirements 3.1, 3.2, and 3.3.
    data, errors = await scrape_smart(request.url)
    
    if data:
        # If scraping succeeded (either static or dynamic), return the data
        return {"result": data}
    else:
        # If both attempts failed, return a valid JSON structure with the error details
        return {
            "result": {
                "url": request.url,
                "scrapedAt": datetime.utcnow().isoformat() + "Z",
                "meta": {},
                "sections": [],
                "errors": errors
            }
        }