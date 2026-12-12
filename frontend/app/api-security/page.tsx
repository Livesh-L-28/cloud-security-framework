"use client";

import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/app-shell";
import { SeverityBadge } from "@/components/ui/severity-badge";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function ApiSecurityPage() {
  const { session } = useAuth();
  const token = session?.token ?? "";

  const findingsQ = useQuery({
    queryKey: ["findings", "API"],
    queryFn: () => api.listFindings(token, "API"),
    enabled: Boolean(token),
  });

  const apiFindings = findingsQ.data ?? [];

  return (
    <AppShell title="API Security">
      <div className="space-y-4">
        <div className="p-3 rounded border border-[#4C8DFF]/40 bg-[#4C8DFF]/10 text-xs text-[var(--text-secondary)]">
          <strong>Integration Status:</strong> Member 2 ML detectors —{" "}
          <strong>XGBoost Classifier</strong> and{" "}
          <strong>Isolation Forest</strong> (
          <code className="font-mono">feature/api-security</code>) — are pending
          merge. Showing up to 100 recent API findings.
        </div>

        <div className="rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] divide-y divide-[var(--border-subtle)]">
          {apiFindings.length === 0 ? (
            <div className="p-6 text-center text-xs text-[var(--text-muted)]">
              No API security findings ingested yet.
            </div>
          ) : (
            apiFindings.map((f) => (
              <div
                key={f.finding_id}
                className="p-3 flex items-center justify-between text-xs"
              >
                <div>
                  <div className="font-mono font-medium">
                    {f.finding_id} — {f.finding_type}
                    {f.is_synthetic && (
                      <span className="ml-2 text-[10px] px-1.5 py-0.5 rounded border border-amber-500/40 text-amber-300">
                        SYNTHETIC
                      </span>
                    )}
                  </div>
                  <div className="text-[var(--text-muted)]">
                    Endpoint: {f.resource_id} | Confidence:{" "}
                    {(f.confidence * 100).toFixed(0)}%
                  </div>
                </div>
                <SeverityBadge value={f.risk_level ?? f.severity} />
              </div>
            ))
          )}
        </div>
      </div>
    </AppShell>
  );
}
