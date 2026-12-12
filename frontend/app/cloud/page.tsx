"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Cloud, Play } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { SeverityBadge } from "@/components/ui/severity-badge";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

const AWS_CATEGORIES = [
  "S3",
  "IAM",
  "EC2",
  "SECURITY_GROUP",
  "RDS",
  "VPC",
  "LAMBDA",
];

export default function CloudSecurityPage() {
  const { session, canAnalyze } = useAuth();
  const token = session?.token ?? "";
  const qc = useQueryClient();

  const findingsQ = useQuery({
    queryKey: ["findings", "AWS"],
    queryFn: () => api.listFindings(token, "AWS"),
    enabled: Boolean(token),
  });

  const demoMut = useMutation({
    mutationFn: async () => {
      const s = Date.now().toString().slice(-4);
      await api.ingestFinding(token, {
        finding_id: `DEMO-AWS-${s}`,
        source: "AWS",
        resource_id: `demo-bucket-${s}`,
        resource_type: "S3",
        finding_type: "PUBLIC_BUCKET",
        severity: "CRITICAL",
        description: "Synthetic demo: Public access enabled on S3 bucket.",
        confidence: 0.95,
        timestamp: new Date().toISOString(),
        evidence: { public_access: true },
        principal: `role/demo-svc-${s}`,
        is_synthetic: true,
      });
      return api.runAnalyze(token);
    },
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["findings"] }),
  });

  const awsFindings = findingsQ.data ?? [];

  return (
    <AppShell
      title="Cloud Security (AWS)"
      actions={
        canAnalyze ? (
          <button
            onClick={() => demoMut.mutate()}
            disabled={demoMut.isPending}
            className="flex items-center gap-1.5 px-3 py-1 rounded border border-amber-500/40 bg-amber-500/10 text-amber-300 text-xs font-medium disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" />
            {demoMut.isPending ? "Running..." : "Run Synthetic AWS Demo"}
          </button>
        ) : null
      }
    >
      <div className="space-y-4">
        <div className="p-3 rounded border border-[#4C8DFF]/40 bg-[#4C8DFF]/10 text-xs text-[var(--text-secondary)]">
          <strong>Integration Status:</strong> Member 1 live AWS collector (
          <code className="font-mono">feature/aws-scanner</code>) is pending merge.
          Showing up to 100 recent AWS findings, including synthetic demonstration data.
        </div>

        <div className="grid grid-cols-2 md:grid-cols-7 gap-2">
          {AWS_CATEGORIES.map((cat) => {
            const count = awsFindings.filter(
              (f) => f.resource_type.toUpperCase() === cat
            ).length;
            return (
              <div
                key={cat}
                className="p-3 rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)]"
              >
                <div className="flex items-center gap-1.5 text-[11px] text-[var(--text-muted)]">
                  <Cloud className="w-3.5 h-3.5" />
                  {cat}
                </div>
                <div className="text-lg font-semibold tabular-nums mt-1">
                  {count}
                </div>
              </div>
            );
          })}
        </div>

        <div className="rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] divide-y divide-[var(--border-subtle)]">
          {awsFindings.length === 0 ? (
            <div className="p-6 text-center text-xs text-[var(--text-muted)]">
              No AWS findings ingested yet.
            </div>
          ) : (
            awsFindings.map((f) => (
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
                    {f.resource_type}: {f.resource_id}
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
