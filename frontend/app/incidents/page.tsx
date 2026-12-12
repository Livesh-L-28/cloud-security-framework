"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { SeverityBadge } from "@/components/ui/severity-badge";
import { api, Incident } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function IncidentsPage() {
  const { session } = useAuth();
  const token = session?.token ?? "";
  const [selected, setSelected] = useState<Incident | null>(null);

  const incidentsQ = useQuery({
    queryKey: ["incidents"],
    queryFn: () => api.listIncidents(token),
    enabled: Boolean(token),
  });

  const incidents = incidentsQ.data ?? [];
  const active = selected ?? incidents[0] ?? null;

  return (
    <AppShell title="Correlated Incidents">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="p-3 rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] space-y-2">
          <div className="text-xs font-semibold text-[var(--text-secondary)]">
            Incident Queue ({incidents.length})
          </div>
          {incidents.length === 0 ? (
            <p className="text-xs text-[var(--text-muted)]">
              No correlated incidents detected yet.
            </p>
          ) : (
            incidents.map((inc) => (
              <button
                key={inc.incident_id}
                onClick={() => setSelected(inc)}
                className={`w-full text-left p-2.5 rounded border text-xs space-y-1 ${
                  active?.incident_id === inc.incident_id
                    ? "border-[#4C8DFF] bg-[var(--bg-elevated)]"
                    : "border-[var(--border-subtle)] bg-[var(--bg-main)]"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono font-semibold">
                    {inc.incident_id}
                  </span>
                  <SeverityBadge value={inc.incident_status} />
                </div>
                <div className="text-[var(--text-muted)]">
                  Findings: {inc.related_finding_ids.join(", ")}
                </div>
              </button>
            ))
          )}
        </div>

        <div className="lg:col-span-2 p-4 rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)]">
          {!active ? (
            <p className="text-xs text-[var(--text-muted)]">
              Select an incident to inspect correlation evidence.
            </p>
          ) : (
            <div className="space-y-4 text-xs">
              <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-3">
                <div>
                  <div className="font-mono text-sm font-semibold">
                    {active.incident_id}
                  </div>
                  <div className="text-[var(--text-muted)]">
                    Correlation Confidence: {(active.confidence * 100).toFixed(0)}%
                  </div>
                </div>
                <SeverityBadge value={active.incident_status} />
              </div>

              <div className="p-2.5 rounded border border-yellow-500/30 bg-yellow-500/5 text-[var(--text-secondary)]">
                <strong>Note:</strong> Correlation indicates a shared resource,
                identity, or trace identifier—not confirmed causation or breach.
              </div>

              <div>
                <div className="font-semibold text-[var(--text-secondary)] mb-1">
                  Related Findings
                </div>
                <div className="flex flex-wrap gap-2">
                  {active.related_finding_ids.map((id) => (
                    <span
                      key={id}
                      className="font-mono px-2 py-1 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)]"
                    >
                      {id}
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <div className="font-semibold text-[var(--text-secondary)] mb-1">
                  Relationship Types &amp; Reasons
                </div>
                <ul className="list-disc pl-4 space-y-1 text-[var(--text-secondary)]">
                  {active.correlation_reasons.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
