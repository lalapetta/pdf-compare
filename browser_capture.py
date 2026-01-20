import fitz  # PyMuPDF
import threading
import http.server
import socketserver
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

# Check if running in Docker (no Chrome/Edge installed)
IS_DOCKER = os.path.exists("/.dockerenv") or os.environ.get("DOCKER_CONTAINER", False)


def get_pdf_info(pdf_path: str) -> dict:
    """Get page count and dimensions from PDF."""
    doc = fitz.open(pdf_path)
    pages = []
    for page in doc:
        rect = page.rect
        pages.append({
            "width": int(rect.width),
            "height": int(rect.height)
        })
    doc.close()
    return {"page_count": len(pages), "pages": pages}


def start_http_server(directory: str, port: int) -> socketserver.TCPServer:
    """Start a simple HTTP server to serve files from directory."""
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=directory, **kwargs)

        def log_message(self, format, *args):
            pass  # Suppress logging

        def end_headers(self):
            # Force PDFs to display inline instead of download
            if self.path.lower().endswith('.pdf') or '.pdf#' in self.path.lower():
                self.send_header('Content-Disposition', 'inline')
            super().end_headers()

        def guess_type(self, path):
            if path.lower().endswith('.pdf'):
                return 'application/pdf'
            return super().guess_type(path)

    server = socketserver.TCPServer(("", port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def capture_pdf_screenshots(pdf_path: str, output_dir: str = None) -> dict:
    """
    Capture screenshots of a PDF rendered in Chrome, Firefox, and Edge.

    Returns dict with structure:
    {
        "browsers": ["chrome", "firefox", "edge"],
        "pages": [
            {
                "page_num": 1,
                "screenshots": {
                    "chrome": <bytes>,
                    "firefox": <bytes>,
                    "edge": <bytes>
                }
            },
            ...
        ]
    }
    """
    pdf_info = get_pdf_info(pdf_path)
    pdf_name = Path(pdf_path).name
    pdf_dir = str(Path(pdf_path).parent)

    # Start HTTP server
    port = 8765
    server = start_http_server(pdf_dir, port)
    pdf_url = f"http://localhost:{port}/{pdf_name}"

    # Browser configurations - Docker uses Chromium, native uses Chrome/Edge
    if IS_DOCKER:
        browsers_config = [
            {"name": "chromium", "browser": "chromium", "channel": None},
            {"name": "firefox", "browser": "firefox", "channel": None},
        ]
        browser_names = ["chromium", "firefox"]
    else:
        browsers_config = [
            {"name": "chrome", "browser": "chromium", "channel": "chrome"},
            {"name": "firefox", "browser": "firefox", "channel": None},
            {"name": "edge", "browser": "chromium", "channel": "msedge"},
        ]
        browser_names = ["chrome", "firefox", "edge"]

    results = {
        "browsers": browser_names,
        "pages": []
    }

    # Initialize pages structure
    for i in range(pdf_info["page_count"]):
        results["pages"].append({
            "page_num": i + 1,
            "screenshots": {}
        })

    try:
        with sync_playwright() as p:
            for browser_config in browsers_config:
                browser_name = browser_config["name"]

                # Launch browser with PDF viewing enabled
                if browser_config["browser"] == "chromium":
                    browser = p.chromium.launch(
                        headless=True,
                        channel=browser_config["channel"],
                        args=["--disable-pdf-extension"]  # Use built-in PDF viewer
                    )
                else:
                    browser = p.firefox.launch(
                        headless=True,
                        firefox_user_prefs={
                            "pdfjs.disabled": False,  # Enable PDF.js viewer
                        }
                    )

                # Capture each page
                for page_idx, page_info in enumerate(pdf_info["pages"]):
                    # Add padding for browser PDF viewer UI
                    viewport_width = max(page_info["width"] + 100, 900)
                    viewport_height = max(page_info["height"] + 150, 700)

                    context = browser.new_context(
                        viewport={"width": viewport_width, "height": viewport_height},
                        accept_downloads=False  # Prevent download prompts
                    )
                    page = context.new_page()

                    # Navigate to PDF with page number
                    page_url = f"{pdf_url}#page={page_idx + 1}"
                    page.goto(page_url, wait_until="networkidle")

                    # Wait for PDF to render
                    page.wait_for_timeout(2000)

                    # Take screenshot
                    screenshot = page.screenshot(full_page=False)
                    results["pages"][page_idx]["screenshots"][browser_name] = screenshot

                    context.close()

                browser.close()
    finally:
        server.shutdown()

    return results


def save_screenshots(results: dict, output_dir: str) -> list:
    """Save screenshots to files and return list of paths."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    saved_files = []
    for page_data in results["pages"]:
        page_num = page_data["page_num"]
        for browser_name, screenshot_bytes in page_data["screenshots"].items():
            filename = f"page{page_num}_{browser_name}.png"
            filepath = output_path / filename
            with open(filepath, "wb") as f:
                f.write(screenshot_bytes)
            saved_files.append(str(filepath))

    return saved_files
