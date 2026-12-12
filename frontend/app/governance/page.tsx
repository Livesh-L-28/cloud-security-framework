"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { SeverityBadge } from "@/components/ui/severity-badge";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function GovernancePage() {
  const { session, canApprove } = useAuth();
  const token = session?.token ?? "";
  const qc = useQueryClient();
  const [actionError, setActionError] = useState<string | null>(null);

  const approvalsQ = useQuery({
    queryKey: ["approvals"],
    queryFn: () => api.listApprovals(token),
    enabled: Boolean(token),
  });

  const reviewMut = useMutation({
    mutationFn: ({ id, approved }: { id: string; approved: boolean }) =>
      api.reviewApproval(token, id, approved),
    onSuccess: () => {
      setActionError(null);
      void qc.invalidateQueries({ queryKey: ["approvals"] });
      void qc.invalidateQueries({ queryKey: ["audit"] });
    },
    onError: (err) => {
      setActionError(err instanceof Error ? err.message : "Approval failed");
    },
  });

  const approvals = approvalsQ.data ?? [];

  return (
    <AppShell title="Adaptive Governance & Approval Queue">
      <div className="space-y-4">
        <div className="p-3 rounded border border-[#4C8DFF]/40 bg-[#4C8DFF]/10 text-xs text-[var(--text-secondary)]">
          <strong>Dry-Run Governance Notice:</strong> Approvals authorize
          remediation simulation only. Live AWS infrastructure is never modified
          automatically. Self-approval by the requesting analyst is blocked by
          server-side policy.
        </div>

        {actionError && (
          <div className="p-3 rounded border border-red-500/40 bg-red-500/10 text-red-300 text-xs">
            {actionError}
          </div>
        )}

        <div className="rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] divide-y divide-[var(--border-subtle)]">
          {approvals.length === 0 ? (
            <div className="p-6 text-center text-xs text-[var(--text-muted)]">
              No governance approval requests queued.
            </div>
          ) : (
            approvals.map((apr) => {
              const isSelf = apr.requested_by === session?.username;
              return (
                <div
                  key={apr.approval_id}
                  className="p-4 flex flex-wrap items-center justify-between gap-4 text-xs"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-semibold">
                        {apr.approval_id}
                      </span>
                      <SeverityBadge value={apr.approval_status} />
                      <span className="font-mono text-[11px] text-[var(--text-muted)]">
                        Policy: {apr.policy_decision}
                      </span>
                    </div>
                    <div className="text-[var(--text-secondary)]">
                      Target: <span className="font-mono">{apr.target_id}</span>{" "}
                      • {apr.requested_action}
                    </div>
                    <div className="text-[var(--text-muted)]">
                      Requested by: {apr.requested_by}
                      {apr.reviewer_identity &&
                        ` • Reviewed by: ${apr.reviewer_identity}`}
                    </div>
                  </div>

                  {canApprove && apr.approval_status === "PENDING" && (
                    <div className="flex items-center gap-2">
                      {isSelf && (
                        <span className="text-[11px] text-amber-300 mr-2">
                          Self-approval blocked
                        </span>
                      )}
                      <button
                        onClick={() =>
                          reviewMut.mutate({ id: apr.approval_id, approved: true })
                        }
                        disabled={reviewMut.isPending || isSelf}
                        className="px-3 py-1.5 rounded bg-emerald-700 hover:bg-emerald-600 text-white disabled:opacity-40"
                      >
                        Approve
                      </button>
                      <button
                        onClick={() =>
                          reviewMut.mutate({
                            id: apr.approval_id,
                            approved: false,
                          })
                        }
                        disabled={reviewMut.isPending || isSelf}
                        className="px-3 py-1.5 rounded bg-rose-700 hover:bg-rose-600 text-white disabled:opacity-40"
                      >
                        Reject
                      </button>
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>
    </AppShell>
  );
}
