"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function AuditTrailPage() {
  const { session } = useAuth();
  const token = session?.token ?? "";
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const auditQ = useQuery({
    queryKey: ["audit"],
    queryFn: () => api.listAudit(token),
    enabled: Boolean(token),
  });

  const events = auditQ.data ?? [];

  return (
    <AppShell title="Audit Trail">
      <div className="space-y-4">
        <div className="p-3 rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] text-xs text-[var(--text-secondary)]">
          <strong>Tamper-Evident Log:</strong> Events are linked via SHA-256
          hash chaining (<code className="font-mono">event_hash</code> &amp;{" "}
          <code className="font-mono">previous_hash</code>). Hash chaining
          detects post-hoc row modification.
        </div>

        <div className="rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] divide-y divide-[var(--border-subtle)]">
          {events.length === 0 ? (
            <div className="p-6 text-center text-xs text-[var(--text-muted)]">
              No audit events recorded yet.
            </div>
          ) : (
            events.map((ev) => {
              const open = expandedId === ev.event_id;
              return (
                <div key={ev.event_id} className="p-3 text-xs space-y-2">
                  <button
                    onClick={() =>
                      setExpandedId(open ? null : ev.event_id)
                    }
                    className="w-full text-left flex flex-wrap items-center justify-between gap-2"
                  >
                    <div className="font-mono">
                      <span className="font-semibold">{ev.event_id}</span> |{" "}
                      {ev.target_id} | {ev.action} → {ev.new_status}
                    </div>
                    <div className="font-mono text-[11px] text-[var(--text-muted)]">
                      {ev.actor} • {new Date(ev.timestamp).toISOString().slice(0, 19)}Z
                    </div>
                  </button>
                  {open && (
                    <pre className="p-2.5 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)] font-mono text-[11px] overflow-x-auto">
                      {JSON.stringify(ev, null, 2)}
                    </pre>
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
