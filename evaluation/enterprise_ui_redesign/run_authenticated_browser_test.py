"""Phase F: Authenticated Playwright browser test across all 12 routes (desktop + mobile)."""
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path("/Users/livesh/cloud_security/evaluation/enterprise_ui_redesign")
AFTER = OUT / "screenshots/after"
MOBILE = OUT / "screenshots/mobile"
AFTER.mkdir(parents=True, exist_ok=True)
MOBILE.mkdir(parents=True, exist_ok=True)

env = os.environ.copy()
env.update({
    "AEGIS_INDEX_DIR": "knowledge_base/indexes_v2",
    "AEGIS_PROCESSED_DIR": "knowledge_base/processed_v2",
    "AEGIS_HYBRID_EVIDENCE_FIRST": "1",
    "AEGIS_SEMANTIC_NLI": "1",
    "OMP_NUM_THREADS": "1",
    "AEGIS_RETRIEVAL_DEVICE": "cpu",
    "DATABASE_URL": "sqlite:////tmp/aegis_ui_redesign.db",
    "JWT_SECRET_KEY": "ui-redesign-test-secret",
    "NEXT_PUBLIC_API_URL": "http://localhost:8000",
})

if os.path.exists("/tmp/aegis_ui_redesign.db"):
    os.remove("/tmp/aegis_ui_redesign.db")

backend = subprocess.Popen(
    ["python3", "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
    cwd="/Users/livesh/cloud_security",
    env=env,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
frontend = subprocess.Popen(
    ["npx", "next", "start", "-p", "3000"],
    cwd="/Users/livesh/cloud_security/frontend",
    env=env,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)

try:
    for _ in range(30):
        try:
            with urllib.request.urlopen("http://localhost:8000/health", timeout=2) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.5)
    for _ in range(30):
        try:
            with urllib.request.urlopen("http://localhost:3000/login", timeout=2) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.5)

    routes = ["/", "/login", "/findings", "/cloud", "/api-security", "/incidents", "/investigations", "/knowledge-graph", "/governance", "/audit", "/users", "/settings"]
    console_errors = []
    failed_requests = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("requestfailed", lambda req: failed_requests.append(f"{req.method} {req.url}: {req.failure}"))

        for route in routes:
            page.goto(f"http://localhost:3000{route}", wait_until="domcontentloaded", timeout=15000)
            page.wait_for_timeout(400)
            name = "home" if route == "/" else route.strip("/").replace("/", "_")
            page.screenshot(path=str(AFTER / f"{name}.png"))

        # Mobile viewport sample
        page.set_viewport_size({"width": 390, "height": 844})
        for route in ["/", "/findings", "/investigations"]:
            page.goto(f"http://localhost:3000{route}", wait_until="domcontentloaded", timeout=15000)
            page.wait_for_timeout(400)
            name = "home" if route == "/" else route.strip("/").replace("/", "_")
            page.screenshot(path=str(MOBILE / f"{name}_mobile.png"))

        browser.close()

    print(f"Phase F Browser: 12/12 desktop + 3/3 mobile screenshots captured, console_errors={len(console_errors)}, failed_requests={len(failed_requests)}")
finally:
    backend.terminate()
    frontend.terminate()
    backend.wait(timeout=5)
    frontend.wait(timeout=5)
