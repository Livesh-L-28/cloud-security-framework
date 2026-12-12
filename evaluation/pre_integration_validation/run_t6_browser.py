"""T6: Live Playwright browser test against real FastAPI backend and Next.js frontend."""
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path("/Users/livesh/cloud_security/evaluation/pre_integration_validation")
SHOTS = OUT / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)

env = os.environ.copy()
env.update({
    "AEGIS_INDEX_DIR": "knowledge_base/indexes_v2",
    "AEGIS_PROCESSED_DIR": "knowledge_base/processed_v2",
    "AEGIS_HYBRID_EVIDENCE_FIRST": "1",
    "AEGIS_SEMANTIC_NLI": "1",
    "OMP_NUM_THREADS": "1",
    "AEGIS_RETRIEVAL_DEVICE": "cpu",
    "DATABASE_URL": "sqlite:////tmp/aegis_t6_browser.db",
    "JWT_SECRET_KEY": "t6-browser-test-secret",
    "NEXT_PUBLIC_API_URL": "http://127.0.0.1:8001",
})

if os.path.exists("/tmp/aegis_t6_browser.db"):
    os.remove("/tmp/aegis_t6_browser.db")

backend = subprocess.Popen(
    ["python3", "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8001"],
    cwd="/Users/livesh/cloud_security",
    env=env,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
frontend = subprocess.Popen(
    ["npx", "next", "start", "-p", "3001"],
    cwd="/Users/livesh/cloud_security/frontend",
    env=env,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)

try:
    for _ in range(30):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8001/health", timeout=2) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.5)

    for _ in range(30):
        try:
            with urllib.request.urlopen("http://127.0.0.1:3001/login", timeout=2) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.5)

    routes = ["/", "/login", "/findings", "/cloud", "/api-security", "/incidents", "/investigations", "/knowledge-graph", "/governance", "/audit", "/users", "/settings"]
    console_errors = []
    failed_requests = []
    route_results = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("requestfailed", lambda req: failed_requests.append(f"{req.method} {req.url}: {req.failure}"))

        for route in routes:
            page.goto(f"http://127.0.0.1:3001{route}", wait_until="domcontentloaded", timeout=15000)
            page.wait_for_timeout(500)
            name = "home" if route == "/" else route.strip("/").replace("/", "_")
            page.screenshot(path=str(SHOTS / f"{name}.png"))
            route_results[route] = {"status": "LOADED", "title": page.title()}

        browser.close()

    res = {
        "routes_tested": len(routes),
        "routes_loaded": len(route_results),
        "console_errors": console_errors,
        "failed_requests": failed_requests,
        "route_results": route_results,
    }
    with open(OUT / "browser_results.json", "w") as f:
        json.dump(res, f, indent=2)
    print(f"T6 Browser: {len(route_results)}/{len(routes)} routes loaded, console_errors={len(console_errors)}, failed_requests={len(failed_requests)}")
finally:
    backend.terminate()
    frontend.terminate()
    backend.wait(timeout=5)
    frontend.wait(timeout=5)
