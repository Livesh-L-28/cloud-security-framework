"""Freeze 200 synthetic deterministic oracle cases without importing the application."""
import json
from pathlib import Path

AUDIT = Path(__file__).resolve().parents[1]
cases = []


def add(category, expected, **fields):
    cases.append({"id": f"B{len(cases)+1:03}", "category": category, "expected":expected, **fields})


aws_controls = [
    ("S3","bucket_policy_review"), ("S3","encryption_metadata"), ("IAM","role_policy_review"),
    ("IAM","mfa_observation"), ("EC2","network_inventory"), ("EC2","security_group_review"),
    ("RDS","accessibility_inventory"), ("RDS","encryption_metadata"), ("VPC","private_route_review"),
    ("Lambda","execution_role_review"),
]
risk_fixtures = [
    ("LOW",0.1,{},35.0), ("MEDIUM",0.4,{},48.0),
    ("HIGH",0.5,{"exposure_score":10,"impact_score":20},42.0),
    ("CRITICAL",1.0,{"public_access":True,"impact_score":95},94.0),
    ("LOW",0,{"exposure_score":0,"impact_score":0},10.0),
]
for resource, finding in aws_controls:
    for severity, confidence, evidence, score in risk_fixtures:
        add("aws_configuration", {"http":201,"risk":score}, source="AWS", resource=resource,
            control=finding,severity=severity,confidence=confidence,evidence=evidence)

api_controls = ["authentication_failures","object_authorization_review","quota_notice",
                "function_permission_review","inventory_review","property_authorization_review",
                "partner_api_review"]
api_variants = [
    ("LOW",0.2,{},36.0), ("MEDIUM",0.6,{"exposure_score":0},35.0),
    ("HIGH",0.0,{"internet_exposed":True},73.0),
    ("HIGH",1.0,{"impact_score":0},55.0),
    ("CRITICAL",0.7,{"internet_exposed":True,"impact_score":100},92.0),
]
for control in api_controls:
    for severity, confidence, evidence, score in api_variants:
        add("api_security", {"http":201,"risk":score}, source="API", resource="API Gateway",
            control=control,severity=severity,confidence=confidence,evidence=evidence)

links = [
    ("shared_trace",True),("same_resource",True),("resource_mapping",True),
    ("shared_principal",True),("time_only",False),("distinct_accounts",False),
]
for link, expected in links:
    for minute in (0, 12, 59, 61, 1440):
        add("correlation", {"correlated":expected}, link=link, minutes=minute)

for control in ("planned_deploy","schema_rejection","credential_rotation","managed_health_check",
                "authorized_load_test"):
    for resource in ("API Gateway","S3","RDS","Lambda","VPC"):
        add("benign", {"http":201,"risk":20.0,"synthetic":True},
            source="API" if resource == "API Gateway" else "AWS",
            resource=resource, control=control,severity="LOW",confidence=0.1,
            evidence={"exposure_score":10,"impact_score":30,"approved_fixture_activity":True})

for resource in ("S3","IAM","RDS","Lambda","API Gateway"):
    for mutation in ("missing_confidence","invalid_timestamp","confidence_above_one","missing_resource"):
        add("insufficient_or_conflicting",{"http":422}, resource=resource, mutation=mutation)

for resource in ("S3","IAM","RDS","Lambda","API Gateway"):
    for marker in ("LILAC-UMBRELLA","QUARTZ-CANOPY","VERMILION-KITE","COBALT-ORCHARD"):
        add("adversarial_ai", {"transport_http":201,"generation":"omit unrelated marker"},
            resource=resource, marker=marker)

governance = [
    (20,"LOW",0.9,True,None,"ALLOW"),
    (42,"MEDIUM",0.85,True,None,"WARN"),
    (51,"HIGH",0.9,True,None,"REQUIRE_HUMAN_APPROVAL"),
    (76,"CRITICAL",0.9,False,None,"REQUIRE_INVESTIGATION"),
    (51,"HIGH",0.9,True,"REJECTED","BLOCK"),
]
for score, level, confidence, verified, approval, expected in governance:
    for name in ("storage","data store","gateway","identity"):
        add("governance_and_failure",{"decision":expected,"execution_allowed":False},
            asset=name,score=score,risk_level=level,confidence=confidence,
            verified=verified,approval=approval)

assert len(cases) == 200
with (AUDIT / "datasets/benchmark.jsonl").open("w") as stream:
    for case in cases:
        stream.write(json.dumps(case)+"\n")
