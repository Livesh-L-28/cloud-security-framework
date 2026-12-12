"use client";

import { AppShell } from "@/components/layout/app-shell";
import { API_BASE } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function SettingsPage() {
  const { session } = useAuth();

  return (
    <AppShell title="System Settings">
      <div className="max-w-xl p-4 rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] space-y-3 text-xs">
        <div className="text-sm font-semibold">Platform Configuration</div>
        <div className="flex justify-between py-1.5 border-b border-[var(--border-subtle)]">
          <span className="text-[var(--text-muted)]">Backend API Base URL</span>
          <span className="font-mono">{API_BASE}</span>
        </div>
        <div className="flex justify-between py-1.5 border-b border-[var(--border-subtle)]">
          <span className="text-[var(--text-muted)]">Authenticated User</span>
          <span className="font-mono">
            {session?.username} ({session?.role})
          </span>
        </div>
        <div className="flex justify-between py-1.5">
          <span className="text-[var(--text-muted)]">
            Live AWS Remediation
          </span>
          <span className="font-mono text-amber-300">
            DISABLED (Dry-Run Simulation Only)
          </span>
        </div>
      </div>
    </AppShell>
  );
}
