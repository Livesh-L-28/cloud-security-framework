"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { SeverityBadge } from "@/components/ui/severity-badge";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

const AGENTS = [
  "1. Cloud Security Agent",
  "2. API Security Agent",
  "3. Threat Correlation Agent",
  "4. Investigation Agent",
  "5. Verification Agent",
  "6. Governance Agent",
];

export default function InvestigationsPage() {
  const { session } = useAuth();
  const token = session?.token ?? "";
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const findingsQ = useQuery({
    queryKey: ["findings"],
    queryFn: () => api.listFindings(token),
    enabled: Boolean(token),
  });

  const activeId = selectedId ?? findingsQ.data?.[0]?.finding_id ?? null;

  const detailQ = useQuery({
    queryKey: ["finding-detail", activeId],
    queryFn: () => api.getFindingDetail(token, activeId!),
    enabled: Boolean(token && activeId),
  });

  return (
    <AppShell title="AI Investigations">
      <div className="space-y-4">
        <div className="p-3 rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)]">
          <div className="text-[11px] font-semibold text-[var(--text-muted)] mb-2">
            SIX-AGENT LANGGRAPH ORCHESTRATION PIPELINE
          </div>
          <div className="grid grid-cols-2 md:grid-cols-6 gap-2">
            {AGENTS.map((a) => (
              <div
                key={a}
                className="px-2.5 py-2 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)] text-[11px] font-mono text-[var(--text-secondary)]"
              >
                {a}
              </div>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="p-3 rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] space-y-2">
            <div className="text-xs font-semibold text-[var(--text-secondary)]">
              Recent findings
            </div>
            {(findingsQ.data ?? []).map((f) => (
              <button
                key={f.finding_id}
                onClick={() => setSelectedId(f.finding_id)}
                className={`w-full text-left p-2 rounded border text-xs ${
                  activeId === f.finding_id
                    ? "border-[#4C8DFF] bg-[var(--bg-elevated)]"
                    : "border-[var(--border-subtle)] bg-[var(--bg-main)]"
                }`}
              >
                <div className="font-mono font-medium">{f.finding_id}</div>
                <div className="text-[11px] text-[var(--text-muted)]">
                  {f.source} • {f.finding_type}
                </div>
              </button>
            ))}
          </div>

          <div className="lg:col-span-2 p-4 rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] text-xs space-y-4">
            {!detailQ.data?.analysis ? (
              <p className="text-[var(--text-muted)]">
                No AI investigation available for the selected finding.
              </p>
            ) : (
              <>
                <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
                  <span className="font-mono text-sm font-semibold">
                    {detailQ.data.finding.finding_id}
                  </span>
                  <SeverityBadge
                    value={
                      detailQ.data.analysis.investigation_status
                    }
                  />
                </div>
                <div>
                  <div className="font-semibold text-[var(--text-secondary)] mb-1">
                    Investigation Summary
                  </div>
                  <p className="text-sm">{detailQ.data.analysis.summary}</p>
                </div>
                <div>
                  <div className="font-semibold text-[var(--text-secondary)] mb-1">
                    {detailQ.data.analysis.verification_passed ? "Observed Facts" : "Unverified observations"}
                  </div>
                  <ul className="list-disc pl-4 space-y-1">
                    {detailQ.data.analysis.observed_facts.map((fact, i) => (
                      <li key={i}>{fact}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <div className="font-semibold text-[var(--text-secondary)] mb-1">
                    Retrieved Evidence Citations
                  </div>
                  {detailQ.data.analysis.evidence_citations.length === 0 ? (
                    <p className="text-[var(--text-muted)]">
                      No citations recorded.
                    </p>
                  ) : (
                    <div className="space-y-1.5">
                      {detailQ.data.analysis.evidence_citations.map((c) => (
                        <div
                          key={c.chunk_id}
                          className="p-2 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)]"
                        >
                          <div className="font-mono text-[11px]">
                            {c.chunk_id} — {c.document_title}
                          </div>
                          {c.source_url && (
                            <a
                              href={c.source_url}
                              target="_blank"
                              rel="noreferrer"
                              className="text-[#4C8DFF] hover:underline text-[11px]"
                            >
                              {c.source_url}
                            </a>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
                {detailQ.data.analysis.limitations.length > 0 && (
                  <div>
                    <div className="font-semibold text-[var(--text-secondary)] mb-1">
                      Limitations
                    </div>
                    <ul className="list-disc pl-4 text-amber-300 space-y-1">
                      {detailQ.data.analysis.limitations.map((lim, i) => (
                        <li key={i}>{lim}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
