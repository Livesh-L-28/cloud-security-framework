"""Exercise the existing production build against a loopback FastAPI server."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time

import httpx
from playwright.sync_api import sync_playwright

AUDIT = Path(__file__).resolve().parent
ROOT = AUDIT.parents[1]
INTERACTIVE = os.getenv("AEGIS_INTERACTIVE_BROWSER") == "1"
SCREENSHOTS = AUDIT / "screenshots" / ("interactive" if INTERACTIVE else "")
PAGES = ["/", "/findings", "/cloud", "/api-security", "/incidents", "/investigations",
         "/knowledge-graph", "/governance", "/audit", "/users", "/settings"]


def wait_for(url, proc):
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"Server exited with status {proc.returncode}")
        try:
            if httpx.get(url, timeout=1).status_code < 400:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Server startup timed out at {url}")


def main(directory, report):
    os.environ.update(DATABASE_URL=f"sqlite:///{directory}/browser.db",
                      JWT_SECRET_KEY=secrets.token_urlsafe(48),
                      AWS_EC2_METADATA_DISABLED="true", ENV="production")

    from alembic import command
    from alembic.config import Config
    from backend.auth import hash_password
    from database.models import ApprovalRecordORM, IncidentORM, SecurityAnalysisORM, UserORM
    from database.session import SessionLocal

    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")
    password = secrets.token_urlsafe(24)
    with SessionLocal() as db:
        db.add(UserORM(username="audit-admin", password_hash=hash_password(password),
                       role="ADMIN", is_active=True))
        db.commit()
    processes = []
    handles = []
    try:
        targets = [
            ("backend", [sys.executable, "-m", "uvicorn", "backend.main:app", "--host",
                         "127.0.0.1", "--port", "18000"], ROOT, "http://127.0.0.1:18000/health"),
            ("frontend", ["node", "node_modules/next/dist/bin/next", "start", "--hostname",
                          "127.0.0.1", "--port", "13000"], ROOT / "frontend", "http://127.0.0.1:13000/login"),
        ]
        for name, args, cwd, url in targets:
            handle = (AUDIT / "security" / f"browser_{name}{'_interactive' if INTERACTIVE else ''}.txt").open("w")
            handles.append(handle)
            proc = subprocess.Popen(args, cwd=cwd, stdout=handle, stderr=subprocess.STDOUT)
            processes.append(proc)
            wait_for(url, proc)

        api = "http://127.0.0.1:18000"
        account = {"username": "audit-admin", "password": password}
        login = httpx.post(f"{api}/api/auth/login", json=account)
        login.raise_for_status()
        headers = {"Authorization": f'Bearer {login.json()["access_token"]}'}
        for kind, tag in (("AWS", "s3"), ("API", "api")):
            finding = {
                "finding_id": f"BROWSER-SYNTHETIC-{tag}", "source": kind, "resource_id": f"audit-{tag}",
                "resource_type": tag, "finding_type": "audit_fixture", "severity": "MEDIUM",
                "description": "Synthetic browser audit finding.", "confidence": 0.8,
                "timestamp": "2026-12-09T12:00:00Z", "is_synthetic": True,
            }
            httpx.post(f"{api}/api/findings", json=finding, headers=headers).raise_for_status()
        if INTERACTIVE:
            smoke = [json.loads(line) for line in (AUDIT / "raw_responses/smoke.jsonl").read_text().splitlines()]
            recorded = next(row["persisted"]["analysis"] for row in smoke if row["case"] == "S08")
            now = datetime.now(timezone.utc)
            with SessionLocal() as db:
                db.add(SecurityAnalysisORM(finding_id="BROWSER-SYNTHETIC-s3", **recorded))
                db.add(IncidentORM(
                    incident_id="BROWSER-SYNTHETIC-INC",related_finding_ids=["BROWSER-SYNTHETIC-s3","BROWSER-SYNTHETIC-api"],
                    relationship_types=["SHARED_TRACE_OR_REQUEST_ID"],correlation_reasons=["Synthetic browser association"],
                    supporting_evidence={"shared_trace_id":"synthetic-browser-trace"},confidence=0.85,
                    incident_status="NEEDS_INVESTIGATION",created_at=now,
                ))
                db.add(ApprovalRecordORM(
                    approval_id="BROWSER-SYNTHETIC-APR",target_id="BROWSER-SYNTHETIC-s3",
                    requested_action="Synthetic review request",requested_by="fixture-analyst",
                    approval_status="PENDING",policy_decision="REQUIRE_HUMAN_APPROVAL",
                    created_at=now,expires_at=now+timedelta(hours=1),
                ))
                db.commit()
            report["preseeded_views"] = ["recorded S08 smoke analysis copied for browser display",
                                         "synthetic incident and valid approval via ORM"]
        backend = httpx.get(f"{api}/api/risk-summary", headers=headers)
        backend.raise_for_status()
        report["backend_risk_summary"] = backend.json()

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=[
                "--host-resolver-rules=MAP localhost:3000 127.0.0.1:13000,MAP localhost:8000 127.0.0.1:18000"
            ])
            report["chromium"] = browser.version
            page = browser.new_page(viewport={"width": 1920, "height": 1080})
            errors = report["errors"]
            page.on("pageerror", lambda error: errors.append({"page_error": str(error)}))
            page.on("console", lambda msg: errors.append({"console": msg.text})
                    if msg.type == "error" else None)
            page.on("requestfailed", lambda request: errors.append(
                {"url": request.url, "failure": request.failure}))
            responses = []
            page.on("response", lambda response: responses.append(
                {"url": response.url, "status": response.status}
            ) if ":8000/" in response.url else None)

            base = "http://localhost:3000"
            page.goto(base + "/login")
            page.screenshot(path=SCREENSHOTS / "login.png")
            page.locator('input[autocomplete="username"]').fill(account["username"])
            page.locator('input[autocomplete="current-password"]').fill(password)
            page.get_by_role("button", name="Sign In").click()
            page.wait_for_url(base + "/")
            report["login"] = "PASS"
            for route in PAGES:
                before = len(responses)
                page.goto(base + route, wait_until="networkidle")
                body = page.locator("body").inner_text()
                title = page.locator("h1").all_text_contents()
                screenshot = "overview" if route == "/" else route[1:]
                page.screenshot(path=SCREENSHOTS / f"{screenshot}.png")
                report["pages"].append({
                    "route": route, "title": title, "api_responses": responses[before:],
                    "synthetic_label": "synthetic" in body.lower(),
                    "landed": page.url == base + route,
                    "visible_text": body[:2500],
                })
            if INTERACTIVE:
                report["interaction"] = exercise_views(page, base, report["backend_risk_summary"])
            report["viewports"] = []
            for width, height in ((1920,1080),(1440,900),(1280,720),(768,1024),(390,844)):
                page.set_viewport_size({"width": width, "height": height})
                for route in ("/", "/findings", "/investigations", "/knowledge-graph"):
                    page.goto(base + route, wait_until="networkidle")
                    overflow = page.evaluate("document.documentElement.scrollWidth - innerWidth")
                    report["viewports"].append(dict(width=width,height=height,route=route,overflow=overflow))
                    label = route.strip("/") or "overview"
                    page.screenshot(path=SCREENSHOTS / f"{label}-{width}x{height}.png")
            page.set_viewport_size({"width": 1920, "height": 1080})
            page.get_by_role("button", name="Sign Out").click()
            page.wait_for_url(base + "/login")
            report["logout"] = "PASS"
            browser.close()
        report["status"] = "PARTIALLY VERIFIED"
    finally:
        for process in reversed(processes):
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        for handle in handles:
            handle.close()


def exercise_views(page, base, summary):
    from playwright.sync_api import expect

    results = {}

    def checked(name, callback):
        try:
            callback()
        except Exception as exc:
            results[name] = {"status":"FAIL","error":str(exc)}
        else:
            results[name] = {"status":"PASS"}

    page.set_default_timeout(5000)
    page.goto(base + "/",wait_until="networkidle")
    checked("overview_total_matches_api", lambda: expect(
        page.get_by_text("Total Findings",exact=True).locator("..")
    ).to_contain_text(str(summary["total_findings"])))

    def findings():
        page.goto(base + "/findings",wait_until="networkidle")
        expect(page.get_by_role("row",name="BROWSER-SYNTHETIC-api",exact=False)).to_be_visible()
        page.locator("select").first.select_option("AWS")
        expect(page.get_by_role("row",name="BROWSER-SYNTHETIC-api",exact=False)).to_have_count(0)
        page.get_by_role("button",name="Reset",exact=True).click()
        expect(page.get_by_role("row",name="BROWSER-SYNTHETIC-api",exact=False)).to_be_visible()
        page.get_by_placeholder("Search finding ID, resource, or type...").fill("BROWSER-SYNTHETIC-s3")
        expect(page.get_by_role("row",name="BROWSER-SYNTHETIC-api",exact=False)).to_have_count(0)
        page.get_by_role("row",name="BROWSER-SYNTHETIC-s3",exact=False).click()
        close = page.get_by_role("button", name="Close drawer")
        expect(close).to_be_visible()
        expect(page.get_by_text("RETRY_EXHAUSTED", exact=True)).to_be_visible()
        page.screenshot(path=SCREENSHOTS/"findings-drawer.png")
        close.click()
        expect(close).to_have_count(0)

    def citations():
        page.goto(base + "/investigations",wait_until="networkidle")
        page.get_by_role("button",name="BROWSER-SYNTHETIC-s3",exact=False).click()
        expect(page.get_by_text("RETRY_EXHAUSTED", exact=True)).to_be_visible()
        expect(page.get_by_text("No citations recorded.", exact=True)).to_be_visible()
        page.screenshot(path=SCREENSHOTS/"investigation-citations.png")

    def review():
        page.goto(base + "/governance",wait_until="networkidle")
        page.get_by_role("button",name="Reject",exact=True).click()
        expect(page.get_by_text("REJECTED",exact=True)).to_be_visible()
        page.screenshot(path=SCREENSHOTS/"governance-rejected.png")
        page.goto(base + "/audit",wait_until="networkidle")
        page.get_by_role("button",name="APPROVAL_REVIEWED",exact=False).click()
        expect(page.locator("pre")).to_contain_text("BROWSER-SYNTHETIC-APR")

    def incidents():
        page.goto(base + "/incidents",wait_until="networkidle")
        page.get_by_role("button",name="BROWSER-SYNTHETIC-INC",exact=False).click()
        expect(page.get_by_text("Synthetic browser association",exact=False)).to_be_visible()

    checked("findings_filters_and_drawer", findings)
    checked("recorded_unverified_status_and_empty_citations", citations)
    checked("authorized_rejection_and_audit_expand", review)
    checked("incident_selection", incidents)
    return results


if __name__ == "__main__":
    report = {"status": "BLOCKED", "pages": [], "errors": []}
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix="aegis-browser-") as directory:
            main(directory, report)
    except Exception as exc:
        report["blocker"] = str(exc)
        raise
    finally:
        (AUDIT / ("security/browser_interactive.json" if INTERACTIVE else "security/browser.json")).write_text(json.dumps(report, indent=2) + "\n")
