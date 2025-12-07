import httpx
from bs4 import BeautifulSoup
from datetime import datetime
from playwright.async_api import async_playwright

# ---------------------------------------------------------
# Helper: HTML Parsing Logic (Reused by Static & Dynamic)
# Requirement 3.2: "Reuse your existing section parsing logic"
# ---------------------------------------------------------
def parse_html(html_content, url):
    soup = BeautifulSoup(html_content, "html.parser")
    
    # 1. Extract Metadata
    title = soup.title.string if soup.title else ""
    description = ""
    meta_desc = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", attrs={"property": "og:description"})
    if meta_desc:
        description = meta_desc.get("content", "")
    language = soup.html.get("lang", "en")
    canonical = soup.find("link", rel="canonical")
    canonical_url = canonical.get("href") if canonical else None

    meta = {
        "title": title.strip() if title else "",
        "description": description.strip(),
        "language": language,
        "canonical": canonical_url
    }

    # 2. Extract Sections
    sections = []
    headings = soup.find_all(['h1', 'h2', 'h3'])

    if not headings:
        # Fallback for pages with no headings
        body_text = soup.body.get_text(separator=" ", strip=True)[:500] if soup.body else ""
        raw_html = str(soup.body)[:500] + "..." if soup.body else ""
        sections.append({
            "id": "main-0",
            "type": "unknown",
            "label": "Main Content",
            "sourceUrl": url,
            "content": {
                "headings": [],
                "text": body_text,
                "links": [],
                "images": [],
                "lists": [],
                "tables": [],
                "rawHtml": raw_html,
                "truncated": True
            },
            "interactions": {"clicks": [], "scrolls": 0, "pages": []}
        })
    else:
        for idx, tag in enumerate(headings):
            section_content = []
            links = []
            images = []
            
            # Iterate siblings until next header
            curr = tag.next_sibling
            while curr and curr.name not in ['h1', 'h2', 'h3']:
                if curr.name:
                    text = curr.get_text(strip=True)
                    if text: section_content.append(text)
                    
                    if curr.name == 'a':
                        links.append({"text": curr.get_text(strip=True), "href": curr.get('href')})
                    for a in curr.find_all('a'):
                        links.append({"text": a.get_text(strip=True), "href": a.get('href')})
                        
                    if curr.name == 'img':
                        images.append({"src": curr.get('src'), "alt": curr.get('alt', '')})
                    for img in curr.find_all('img'):
                        images.append({"src": img.get('src'), "alt": img.get('alt', '')})
                curr = curr.next_sibling

            full_text = " ".join(section_content)
            
            sections.append({
                "id": f"section-{idx}",
                "type": "section",
                "label": tag.get_text(strip=True)[:50],
                "sourceUrl": url,
                "content": {
                    "headings": [tag.get_text(strip=True)],
                    "text": full_text[:1000], 
                    "links": links,
                    "images": images,
                    "lists": [],
                    "tables": [],
                    "rawHtml": str(tag)[:200] + "...",
                    "truncated": True
                },
                "interactions": {"clicks": [], "scrolls": 0, "pages": []} 
            })

    return meta, sections

# ---------------------------------------------------------
# Static Scraper
# ---------------------------------------------------------
async def scrape_static(url: str):
    async with httpx.AsyncClient(follow_redirects=True) as client:
        try:
            response = await client.get(url, timeout=10.0)
            response.raise_for_status()
        except Exception as e:
            return None, [{"message": str(e), "phase": "fetch"}]

    meta, sections = parse_html(response.text, url)
    
    result = {
        "url": url,
        "scrapedAt": datetime.utcnow().isoformat() + "Z",
        "meta": meta,
        "sections": sections,
        "interactions": {"clicks": [], "scrolls": 0, "pages": [url]}, # Static has no interactions
        "errors": []
    }
    return result, []

# ---------------------------------------------------------
# Dynamic Scraper (Playwright)
# Requirements: 3.2 (JS), 3.3 (Clicks/Scrolls)
# ---------------------------------------------------------
async def scrape_dynamic(url: str):
    interactions = {"clicks": [], "scrolls": 0, "pages": [url]}
    errors = []
    
    async with async_playwright() as p:
        # Launch Browser
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        try:
            # Navigate
            await page.goto(url, wait_until="networkidle", timeout=30000)
            
            # -------------------------------------------------
            # Interaction Strategy: Scroll & Pagination
            # -------------------------------------------------
            # We scroll to bottom 3 times to trigger infinite scroll
            for i in range(3):
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(1000) # Wait for content to load
                interactions["scrolls"] += 1
            
            # -------------------------------------------------
            # Interaction Strategy: Clicks
            # -------------------------------------------------
            # Try to find "Load More" or "Show More" buttons
            # This is a generic selector strategy
            buttons = page.locator("button:has-text('Load More'), button:has-text('Show More'), [role='button']:has-text('Load More')")
            count = await buttons.count()
            
            if count > 0:
                # Click the first one found
                try:
                    btn_text = await buttons.first.inner_text()
                    await buttons.first.click(timeout=3000)
                    interactions["clicks"].append(f"Clicked button: {btn_text}")
                    await page.wait_for_timeout(2000) # Wait for new content
                except Exception as e:
                    interactions["clicks"].append(f"Failed click: {str(e)}")

            # Extract HTML after interactions
            content = await page.content()
            
        except Exception as e:
            errors.append({"message": str(e), "phase": "playwright_render"})
            content = "" # Fail gracefully
            
        await browser.close()

    if not content:
        return None, errors

    # Parse the dynamically rendered HTML
    meta, sections = parse_html(content, url)

    # Attach interaction data to the result
    result = {
        "url": url,
        "scrapedAt": datetime.utcnow().isoformat() + "Z",
        "meta": meta,
        "sections": sections,
        "interactions": interactions,
        "errors": errors
    }
    return result, errors

# ---------------------------------------------------------
# Main Logic: Fallback Strategy
# ---------------------------------------------------------
async def scrape_smart(url: str):
    # 1. Try Static first
    data, errors = await scrape_static(url)
    
    # 2. Heuristic: If static failed or returned very little content (< 3 sections), try Dynamic
    is_insufficient = False
    if data:
        if len(data['sections']) < 1 or (len(data['sections']) == 1 and data['sections'][0]['type'] == 'unknown'):
            is_insufficient = True
            
    if not data or is_insufficient:
        print(f"Static scraping insufficient for {url}. Switching to Playwright...")
        dynamic_data, dynamic_errors = await scrape_dynamic(url)
        
        # If dynamic worked, use it. Otherwise, fallback to whatever static gave us (if any)
        if dynamic_data:
            return dynamic_data, dynamic_errors
        else:
            # If dynamic failed completely, return static data (if it existed) plus dynamic errors
            if data:
                data['errors'].extend(dynamic_errors)
                return data, data['errors']
            else:
                return None, errors + dynamic_errors

    return data, errors