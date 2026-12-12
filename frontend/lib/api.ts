export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type UserRole = "ADMIN" | "ANALYST" | "APPROVER" | "VIEWER";

export interface AuthSession {
  token: string;
  username: string;
  role: UserRole;
}

export interface Finding {
  finding_id: string;
  source: "AWS" | "API";
  resource_id: string;
  resource_type: string;
  finding_type: string;
  severity: string;
  confidence: number;
  timestamp: string;
  is_synthetic: boolean;
  risk_score: number | null;
  risk_level: string | null;
}

export interface FindingDetail {
  finding: Finding & { description: string };
  analysis: {
    summary: string;
    observed_facts: string[];
    potential_impact: string;
    evidence_citations: Array<{
      chunk_id: string;
      document_title: string;
      source_url: string | null;
    }>;
    recommendations: string[];
    limitations: string[];
    investigation_status: string;
    verification_passed: boolean;
    verification_issues: string[];
  } | null;
  governance: {
    risk_level: string;
    action_recommended: string;
    approval_required: boolean;
    policy_reason: string;
    execution_allowed: boolean;
  } | null;
}

export interface RiskSummary {
  total_findings: number;
  aws_findings: number;
  api_findings: number;
  synthetic_findings: number;
  risk_distribution: Record<string, number>;
}

export interface Incident {
  incident_id: string;
  related_finding_ids: string[];
  relationship_types: string[];
  correlation_reasons: string[];
  confidence: number;
  incident_status: string;
}

export interface ApprovalRecord {
  approval_id: string;
  target_id: string;
  requested_action: string;
  requested_by: string;
  approval_status: string;
  reviewer_identity: string | null;
  policy_decision: string;
}

export interface AuditEvent {
  event_id: string;
  timestamp: string;
  target_id: string;
  actor: string;
  action: string;
  new_status: string;
  governance_decision: string;
  event_hash: string;
}

async function fetchJson<T>(
  path: string,
  token?: string,
  init?: RequestInit
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init?.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  login: async (username: string, password: string): Promise<AuthSession> => {
    const res = await fetchJson<{
      access_token: string;
      username: string;
      role: UserRole;
    }>("/api/auth/login", undefined, {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    return { token: res.access_token, username: res.username, role: res.role };
  },
  getRiskSummary: (token: string) =>
    fetchJson<RiskSummary>("/api/risk-summary", token),
  listFindings: async (token: string, source?: Finding["source"]) => {
    const query = new URLSearchParams({ limit: "100", include_total: "false" });
    if (source) query.set("source", source);
    const page = await fetchJson<{ items: Finding[] }>(`/api/findings/page?${query}`, token);
    return page.items;
  },
  pageFindings: (token: string, filters: {
    limit: number;
    offset: number;
    source: string;
    severity: string;
    search: string;
    sort: string;
  }) => {
    const query = new URLSearchParams({
      limit: String(filters.limit), offset: String(filters.offset),
      search: filters.search, sort: filters.sort,
    });
    if (filters.source !== "ALL") query.set("source", filters.source);
    if (filters.severity !== "ALL") query.set("severity", filters.severity);
    return fetchJson<{ items: Finding[]; total: number }>(`/api/findings/page?${query}`, token);
  },
  getFindingDetail: (token: string, id: string) =>
    fetchJson<FindingDetail>(`/api/findings/${encodeURIComponent(id)}`, token),
  listIncidents: (token: string) =>
    fetchJson<Incident[]>("/api/incidents", token),
  listApprovals: (token: string) =>
    fetchJson<ApprovalRecord[]>("/api/governance/approvals", token),
  listAudit: (token: string) => fetchJson<AuditEvent[]>("/api/audit", token),
  ingestFinding: (token: string, payload: Record<string, unknown>) =>
    fetchJson<Finding>("/api/findings", token, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  runAnalyze: (token: string) =>
    fetchJson<Record<string, unknown>>("/api/analyze", token, {
      method: "POST",
      body: JSON.stringify({ finding_ids: [] }),
    }),
  reviewApproval: (token: string, approvalId: string, approved: boolean) =>
    fetchJson<Record<string, unknown>>(
      `/api/governance/approvals/${approvalId}`,
      token,
      {
        method: "POST",
        body: JSON.stringify({
          approved,
          comments: approved ? "Approved via dashboard" : "Rejected via dashboard",
        }),
      }
    ),
};
