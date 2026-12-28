"""Drive the running app in a real browser."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "sample_data"


@pytest.fixture(scope="module")
def app_url():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.headless=true",
            "--server.address=127.0.0.1",
            f"--server.port={port}",
        ],
        cwd=ROOT,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(60):
            try:
                urlopen(f"{url}/_stcore/health", timeout=2).close()
                break
            except (URLError, OSError):
                time.sleep(0.5)
        else:
            pytest.fail("The app did not start.")
        yield url
    finally:
        server.terminate()
        server.wait(timeout=10)


@pytest.fixture
def page(app_url):
    # Set PLAYWRIGHT_CHANNEL=chrome to use an installed Chrome instead of Playwright's browser.
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=os.environ.get("PLAYWRIGHT_CHANNEL"))
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(20_000)
        page.goto(app_url)
        yield page
        browser.close()


def test_metric_tile_adds_its_chart(page):
    expect(page.get_by_text("Clicks per day")).to_be_visible(timeout=20_000)
    page.get_by_text("Average CTR", exact=True).click()
    expect(page.get_by_text("CTR per day")).to_be_visible(timeout=20_000)


def test_uploaded_exports_survive_navigation(page):
    page.get_by_text("Upload GSC exports", exact=True).click()
    uploads = page.locator("input[type=file]")
    expect(uploads).to_have_count(2, timeout=20_000)
    uploads.nth(0).set_input_files(sorted((SAMPLE / "current").glob("*.csv")))
    expect(page.get_by_text("Add the previous period's export")).to_be_visible(timeout=20_000)
    uploads.nth(1).set_input_files(sorted((SAMPLE / "previous").glob("*.csv")))
    expect(page.get_by_text("Compared with")).to_be_visible(timeout=20_000)
    page.get_by_role("link", name="CTR drops").click()
    expect(page.get_by_text("Estimated clicks lost to lower CTR")).to_be_visible(timeout=20_000)
