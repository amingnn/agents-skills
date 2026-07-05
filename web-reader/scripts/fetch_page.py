#!/usr/bin/env python3
"""
Fetch and extract content from a web page, including JS-rendered pages.
Uses Playwright for dynamic content, falls back to httpx for static pages.

Usage:
    uv run --with playwright --with httpx fetch_page.py <URL> [--mode text|markdown|html] [--timeout 15]
"""

import argparse
import sys


def fetch_static(url: str) -> str:
    import httpx
    resp = httpx.get(url, follow_redirects=True, timeout=15)
    resp.raise_for_status()
    return resp.text


def fetch_dynamic(url: str, timeout: int) -> str:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="networkidle", timeout=timeout * 1000)
        content = page.content()
        browser.close()
    return content


def html_to_text(html: str) -> str:
    from html.parser import HTMLParser

    class TextExtractor(HTMLParser):
        def __init__(self):
            super().__init__()
            self.result = []
            self._skip = False

        def handle_starttag(self, tag, attrs):
            if tag in ("script", "style", "noscript"):
                self._skip = True

        def handle_endtag(self, tag):
            if tag in ("script", "style", "noscript"):
                self._skip = False
            if tag in ("p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr"):
                self.result.append("\n")

        def handle_data(self, data):
            if not self._skip:
                stripped = data.strip()
                if stripped:
                    self.result.append(stripped)

    extractor = TextExtractor()
    extractor.feed(html)
    lines = []
    for chunk in " ".join(extractor.result).split("\n"):
        line = chunk.strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def html_to_markdown(html: str) -> str:
    try:
        import markdownify
        return markdownify.markdownify(html, heading_style="ATX", strip=["script", "style"])
    except ImportError:
        return html_to_text(html)


def main():
    parser = argparse.ArgumentParser(description="Fetch web page content")
    parser.add_argument("url", help="URL to fetch")
    parser.add_argument("--mode", choices=["text", "markdown", "html"], default="markdown",
                        help="Output format (default: markdown)")
    parser.add_argument("--timeout", type=int, default=15,
                        help="Timeout in seconds (default: 15)")
    parser.add_argument("--static", action="store_true",
                        help="Force static fetch (skip JS rendering)")
    args = parser.parse_args()

    try:
        if args.static:
            html = fetch_static(args.url)
        else:
            try:
                html = fetch_dynamic(args.url, args.timeout)
            except Exception:
                html = fetch_static(args.url)

        if args.mode == "html":
            print(html)
        elif args.mode == "markdown":
            print(html_to_markdown(html))
        else:
            print(html_to_text(html))

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
