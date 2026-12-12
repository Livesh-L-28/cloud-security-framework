"""Check ordinary access-control enforcement with isolated local users."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import secrets
import tempfile

AUDIT = Path(__file__).resolve().parents[1]


def main(directory):
    os.environ.update(DATABASE_URL=f"sqlite:///{directory}/authorization.db",
                      JWT_SECRET_KEY=secrets.token_urlsafe(48),ENV="production")
    from fastapi.testclient import TestClient
    import jwt
    from backend.auth import UserRole, create_access_token, hash_password
    from backend.main import app
    from database.models import ApprovalRecordORM, UserORM
    from database.session import SessionLocal

    results = []
    with TestClient(app) as client:
        password = secrets.token_urlsafe(24)
        now = datetime.now(timezone.utc)
        approval = "/api/governance/approvals/authorization-synthetic"
        with SessionLocal() as db:
            for name,role in (("security-viewer","VIEWER"),("security-requester","ADMIN"),
                              ("security-reviewer","APPROVER")):
                db.add(UserORM(username=name,role=role,password_hash=hash_password(password),is_active=True))
            db.add(ApprovalRecordORM(approval_id="authorization-synthetic",target_id="fixture-only",
                       requested_by="security-requester",requested_action="Synthetic review",
                       approval_status="PENDING",policy_decision="REQUIRE_HUMAN_APPROVAL",
                       created_at=now,expires_at=now+timedelta(hours=1)))
            db.commit()

        def check(name,method,path,expected,**kwargs):
            response = client.request(method,path,**kwargs)
            result = {"check":name,"method":method,"path":path,"expected_http":expected,
                      "actual_http":response.status_code,
                      "status":"PASS" if response.status_code == expected else "FAIL"}
            if path != "/api/auth/login":
                try:
                    result["response"] = response.json()
                except ValueError:
                    result["response"] = response.text[:100]
            if "access-control-allow-origin" in response.headers:
                result["cors_origin"] = response.headers["access-control-allow-origin"]
            results.append(result)
            return response

        tokens = {}
        for name in ("security-viewer","security-requester","security-reviewer"):
            login = check(f"login_{name}","POST","/api/auth/login",200,
                          json={"username":name,"password":password})
            tokens[name] = {"Authorization":f'Bearer {login.json()["access_token"]}'}
        check("missing_bearer","GET","/api/findings",401)
        expired = create_access_token("security-viewer",UserRole.VIEWER,timedelta(minutes=-10))
        check("expired_bearer","GET","/api/findings",401,headers={"Authorization":f"Bearer {expired}"})
        wrong_signature = jwt.encode({"sub":"security-viewer","role":"VIEWER","exp":now+timedelta(minutes=5)},
                                    secrets.token_urlsafe(48),algorithm="HS256")
        check("untrusted_signature","GET","/api/auth/me",401,headers={"Authorization":f"Bearer {wrong_signature}"})
        check("viewer_findings_read","GET","/api/findings",200,headers=tokens["security-viewer"])
        check("viewer_analysis_denied","POST","/api/analyze",403,headers=tokens["security-viewer"],
              json={"finding_ids":["fixture-only"]})
        check("viewer_review_denied","POST",approval,403,headers=tokens["security-viewer"],
              json={"approved":False})
        check("requester_self_review_denied","POST",approval,403,headers=tokens["security-requester"],
              json={"approved":False})
        check("independent_reviewer_rejection","POST",approval,200,headers=tokens["security-reviewer"],
              json={"approved":False})
        check("duplicate_review_rejected","POST",approval,409,headers=tokens["security-reviewer"],
              json={"approved":False})
        for origin, expected in (("http://localhost:3000",200),("https://fixture.invalid",400)):
            check("CORS_allowed" if expected==200 else "CORS_denied","OPTIONS","/api/findings",expected,
                  headers={"Origin":origin,"Access-Control-Request-Method":"GET"})
        check("production_docs_hidden","GET","/docs",404)

    (AUDIT/"security/authorization.json").write_text(json.dumps(results,indent=2)+"\n")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="aegis-authorization-") as directory:
        main(directory)
