---
name: web-reader
description: |
  Read and understand web page content from a URL. Use when the user shares a link and wants to know what is on the page, extract text/data, summarize content, or work with JS-rendered pages (SPAs, dynamic content). Triggers on phrases like "读这个网页", "这个链接里有什么", "帮我看看这个页面", "fetch this URL", "what is on this page", "scrape this site".
---

# Web Reader

Read web page content (including JS-rendered pages) and return it in a usable format.

## Workflow

1. Try dynamic fetch first (Playwright headless Chromium) to handle JS-rendered pages.
2. Fall back to static fetch (httpx) if Playwright fails or `--static` is passed.
3. Output as markdown by default; use `--mode text` for plain text or `--mode html` for raw HTML.

## Usage

```bash
uv run --with playwright --with httpx --with markdownify \
  python3 <skill-dir>/scripts/fetch_page.py <URL>
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--mode` | `markdown` | Output format: `text`, `markdown`, `html` |
| `--timeout` | `15` | Page load timeout in seconds |
| `--static` | off | Skip JS rendering, use plain HTTP request |

### Examples

```bash
# Read a page as markdown (default)
uv run --with playwright --with httpx --with markdownify \
  python3 <skill-dir>/scripts/fetch_page.py https://example.com

# Read a static doc page as plain text
uv run --with playwright --with httpx \
  python3 <skill-dir>/scripts/fetch_page.py https://docs.python.org/3/ --mode text --static

# Read a JS-rendered SPA with longer timeout
uv run --with playwright --with httpx --with markdownify \
  python3 <skill-dir>/scripts/fetch_page.py https://some-spa.com --timeout 30
```

## First Run (Playwright Browser Install)

If Playwright's Chromium browser is not yet installed, run once:

```bash
uv run --with playwright python3 -m playwright install chromium
```

## When to Use Static vs Dynamic

- **Static** (`--static`): news articles, documentation, GitHub READMEs, any server-rendered HTML.
- **Dynamic** (default): SPAs, React/Vue/Angular apps, pages with lazy-loaded content, dashboards.

## Output

Print the extracted content to stdout. Summarize, analyze, or answer questions based on the output.
