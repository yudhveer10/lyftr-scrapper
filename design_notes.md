# Design Notes

## Static vs JS Fallback
- **Strategy:** Hybrid "Smart Fallback" (Static First).
- **Details:** The system initiates a request using `httpx` (static). I implemented a heuristic to determine quality: if the static parser extracts **fewer than 1 structured section**, or if the only extracted section is labeled "unknown" (indicating a failure to parse headings), the system marks the result as insufficient. It then triggers the `Playwright` scraper to render the full DOM before re-parsing.

## Wait Strategy for JS
- [x] Network idle
- [x] Fixed sleep
- [ ] Wait for selectors
- **Details:** I use `wait_until="networkidle"` on the initial navigation to ensure the main application bundle loads. For subsequent interactions (infinite scroll/clicks), I utilize a fixed `1000ms` wait (`page.wait_for_timeout`) to allow the DOM to settle, as network idle can be unreliable on modern streaming sites (e.g., Vercel, YouTube).

## Click & Scroll Strategy
- **Click flows implemented:** The scraper targets "Load More" style buttons using a generic text-based selector (`button:has-text('Load More')` and `Show More`). It attempts to click the first match found.
- **Scroll/pagination approach:** I implemented a loop that executes `window.scrollTo(0, document.body.scrollHeight)` to trigger infinite loading.
- **Stop conditions:** The scroll loop is hard-limited to **3 iterations** (Depth = 3) to strictly meet the assignment requirements without risking infinite execution loops.

## Section Grouping & Labels
- **How you group DOM into sections:** I utilized a "Header-to-Header" strategy. The parser identifies all `h1`, `h2`, and `h3` tags. It creates a new section for each heading and aggregates all sibling elements (text, links, images) following that heading until the next heading is encountered.
- **How you derive section `type` and `label`:**
  - `type`: Defaults to "section" (or "unknown" if no header is found).
  - `label`: Derived directly from the heading text (truncated to 50 chars). If no heading exists, it falls back to "Main Content".

## Noise Filtering & Truncation
- **What you filter out:** Currently, the system focuses on content extraction via specific tags (p, a, img) rather than aggressive exclusion. This implicitly filters out some script/style noise but does not explicitly target cookie banners.
- **How you truncate `rawHtml`:** The `rawHtml` field is strictly truncated to 200 characters using Python string slicing to ensure the JSON payload remains lightweight for the frontend viewer.