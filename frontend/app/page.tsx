"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CheckCircle2, RefreshCw, ShieldAlert } from "lucide-react";
import Link from "next/link";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { SecurityMetricStrip } from "@/components/aegis/SecurityMetricStrip";
import { SeverityIndicator } from "@/components/aegis/SeverityIndicator";
import { AppShell } from "@/components/layout/app-shell";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

const SEVERITY_COLORS: Record<string, string> = {
  CRITICAL: "#D73B45",
  HIGH: "#E87B27",
  MEDIUM: "#D4A017",
  LOW: "#4385C4",
};

export default function SecurityCommandCenterPage() {
  const { session } = useAuth();
  const token = session?.token ?? "";
  const [sourceFilter, setSourceFilter] = useState<string>("ALL");
  const [severityFilter, setSeverityFilter] = useState<string>("ALL");

  const summaryQ = useQuery({
    queryKey: ["risk-summary"],
    queryFn: () => api.getRiskSummary(token),
    enabled: Boolean(token),
  });
  const findingsQ = useQuery({
    queryKey: ["findings"],
    queryFn: () => api.listFindings(token),
    enabled: Boolean(token),
  });
  const incidentsQ = useQuery({
    queryKey: ["incidents"],
    queryFn: () => api.listIncidents(token),
    enabled: Boolean(token),
  });
  const approvalsQ = useQuery({
    queryKey: ["approvals"],
    queryFn: () => api.listApprovals(token),
    enabled: Boolean(token),
  });
  const auditQ = useQuery({
    queryKey: ["audit"],
    queryFn: () => api.listAudit(token),
    enabled: Boolean(token),
  });

  const refreshAll = () => {
    void summaryQ.refetch();
    void findingsQ.refetch();
    void incidentsQ.refetch();
    void approvalsQ.refetch();
    void auditQ.refetch();
  };

  const summary = summaryQ.data;
  const allFindings = useMemo(() => findingsQ.data ?? [], [findingsQ.data]);
  const incidents = incidentsQ.data ?? [];
  const approvals = approvalsQ.data ?? [];
  const audit = auditQ.data ?? [];

  const filteredFindings = useMemo(() => {
    return allFindings.filter((f) => {
      if (sourceFilter !== "ALL" && f.source !== sourceFilter) return false;
      if (severityFilter !== "ALL" && f.severity !== severityFilter) return false;
      return true;
    });
  }, [allFindings, sourceFilter, severityFilter]);

  const pendingApprovals = approvals.filter(
    (a) => a.approval_status === "PENDING"
  ).length;
  const verifiedCount = approvals.filter((a) => a.approval_status === "APPROVED").length;
  const investigatedCount = approvals.length;

  const severityData = ["CRITICAL", "HIGH", "MEDIUM", "LOW"].map((level) => ({
    name: level,
    value: summary?.risk_distribution[level] ?? 0,
  }));
  const totalSeverity = severityData.reduce((acc, d) => acc + d.value, 0);

  const pipelineStages = [
    { label: "Ingested", count: allFindings.length },
    { label: "Investigated", count: investigatedCount },
    { label: "Verified", count: verifiedCount },
    { label: "Governance", count: approvals.length },
  ];

  const priorityFindings = [...filteredFindings]
    .sort((a, b) => (b.risk_score ?? 0) - (a.risk_score ?? 0))
    .slice(0, 8);

  return (
    <AppShell title="Security Operations">
      <div className="space-y-4">
        {/* Compact Header & Global Filter Toolbar */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-3">
          <div>
            <h1 className="text-[22px] font-semibold tracking-tight text-[var(--text-primary)]">
              Security Operations
            </h1>
            <p className="text-[12px] text-[var(--text-muted)]">
              Enterprise Cloud &amp; API Posture · Evidence-Grounded AI Intelligence
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Filter by source"
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
              className="h-8 rounded border border-[var(--border-subtle)] bg-[var(--bg-primary)] px-2.5 text-[12px] text-[var(--text-primary)]"
            >
              <option value="ALL">Source: All</option>
              <option value="AWS">AWS</option>
              <option value="API">API</option>
            </select>
            <select
              aria-label="Filter by severity"
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="h-8 rounded border border-[var(--border-subtle)] bg-[var(--bg-primary)] px-2.5 text-[12px] text-[var(--text-primary)]"
            >
              <option value="ALL">Severity: All</option>
              <option value="CRITICAL">Critical</option>
              <option value="HIGH">High</option>
              <option value="MEDIUM">Medium</option>
              <option value="LOW">Low</option>
            </select>
            <button
              type="button"
              onClick={refreshAll}
              className="inline-flex h-8 items-center gap-1.5 rounded border border-[var(--border-subtle)] bg-[var(--bg-primary)] px-3 text-[12px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-elevated)]"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </button>
          </div>
        </div>

        {/* Row 1: Compact Metric Strip */}
        <SecurityMetricStrip
          items={[
            { label: "Total Findings", value: allFindings.length },
            { label: "Critical", value: summary?.risk_distribution.CRITICAL ?? 0, tone: "critical" },
            { label: "High Risk", value: summary?.risk_distribution.HIGH ?? 0, tone: "high" },
            { label: "Active Incidents", value: incidents.length },
            { label: "Verified AI", value: verifiedCount },
            { label: "Pending Approvals", value: pendingApprovals },
          ]}
        />

        {/* Row 2: 12-Column Primary Analytics */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          {/* Left (3 cols): Severity Donut */}
          <div className="rounded-[6px] border border-[var(--border-subtle)] bg-[var(--bg-primary)] p-4 lg:col-span-3">
            <h2 className="mb-2 text-[13px] font-semibold text-[var(--text-primary)]">
              Findings by Severity
            </h2>
            <div className="relative h-44 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={severityData}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={44}
                    outerRadius={66}
                    paddingAngle={2}
                  >
                    {severityData.map((entry) => (
                      <Cell key={entry.name} fill={SEVERITY_COLORS[entry.name]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
              <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                <span className="text-[20px] font-semibold text-[var(--text-primary)]">
                  {totalSeverity}
                </span>
                <span className="text-[11px] text-[var(--text-muted)]">Total</span>
              </div>
            </div>
            <div className="mt-2 grid grid-cols-2 gap-1.5 text-[11px]">
              {severityData.map((d) => (
                <div key={d.name} className="flex items-center justify-between">
                  <span className="flex items-center gap-1.5 text-[var(--text-secondary)]">
                    <span
                      className="h-2 w-2 rounded-full"
                      style={{ backgroundColor: SEVERITY_COLORS[d.name] }}
                    />
                    {d.name}
                  </span>
                  <span className="font-mono font-medium text-[var(--text-primary)]">
                    {d.value}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Center (6 cols): AI Investigation Pipeline */}
          <div className="rounded-[6px] border border-[var(--border-subtle)] bg-[var(--bg-primary)] p-4 lg:col-span-6">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-[13px] font-semibold text-[var(--text-primary)]">
                AI Investigation Pipeline
              </h2>
              <Link
                href="/investigations"
                className="text-[12px] font-medium text-[var(--accent-interactive)] hover:underline"
              >
                Open AI Studio →
              </Link>
            </div>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {pipelineStages.map((stage, idx) => (
                <div
                  key={stage.label}
                  className="relative flex flex-col justify-between rounded border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-3"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-medium uppercase tracking-wider text-[var(--text-muted)]">
                      {stage.label}
                    </span>
                    {idx < pipelineStages.length - 1 && (
                      <ArrowRight className="hidden h-3.5 w-3.5 text-[var(--text-muted)] sm:block" />
                    )}
                  </div>
                  <div className="mt-2 font-mono text-[24px] font-semibold text-[var(--text-primary)]">
                    {stage.count}
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-4 rounded border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-3 text-[12px] text-[var(--text-secondary)]">
              <div className="flex items-center justify-between">
                <span>Active Verification Mode</span>
                <span className="font-mono font-medium text-[var(--status-verified)]">
                  Hybrid Evidence-First + Semantic NLI
                </span>
              </div>
            </div>
          </div>

          {/* Right (3 cols): Coverage & Integration Status */}
          <div className="rounded-[6px] border border-[var(--border-subtle)] bg-[var(--bg-primary)] p-4 lg:col-span-3">
            <h2 className="mb-3 text-[13px] font-semibold text-[var(--text-primary)]">
              Coverage &amp; Integrations
            </h2>
            <div className="space-y-2.5 text-[12px]">
              <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
                <span className="text-[var(--text-secondary)]">AWS Scanner</span>
                <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-[var(--text-muted)]">
                  Not Connected
                </span>
              </div>
              <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
                <span className="text-[var(--text-secondary)]">API ML Engine</span>
                <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-[var(--text-muted)]">
                  Not Connected
                </span>
              </div>
              <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2">
                <span className="text-[var(--text-secondary)]">LLM Runtime</span>
                <span className="font-mono text-[11px] font-medium text-[var(--text-primary)]">
                  llama3.2:3b
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[var(--text-secondary)]">Knowledge Base</span>
                <span className="inline-flex items-center gap-1 font-mono text-[11px] font-medium text-[var(--status-verified)]">
                  <CheckCircle2 className="h-3.5 w-3.5" /> 64 chunks
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Row 2b: Activity Time-Series & Governance Decision Distribution */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <div className="rounded-[6px] border border-[var(--border-subtle)] bg-[var(--bg-primary)] p-4 lg:col-span-8">
            <div className="mb-2 flex items-center justify-between">
              <h2 className="text-[13px] font-semibold text-[var(--text-primary)]">
                Security Activity Time-Series
              </h2>
              <span className="font-mono text-[11px] text-[var(--text-muted)]">
                {auditQ.data?.length ?? 0} audit events
              </span>
            </div>
            {(() => {
              const buckets = new Map<string, number>();
              for (const ev of auditQ.data ?? []) {
                if (!ev.timestamp) continue;
                const d = new Date(ev.timestamp);
                if (Number.isNaN(d.getTime())) continue;
                const key = `${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")} ${String(d.getHours()).padStart(2, "0")}:00`;
                buckets.set(key, (buckets.get(key) ?? 0) + 1);
              }
              const series = Array.from(buckets.entries())
                .sort((a, b) => a[0].localeCompare(b[0]))
                .map(([time, events]) => ({ time, events }));
              if (series.length < 2) {
                return (
                  <div className="flex h-40 flex-col items-center justify-center rounded border border-dashed border-[var(--border-subtle)] bg-[var(--bg-secondary)] px-4 text-center">
                    <span className="text-[12px] font-medium text-[var(--text-secondary)]">
                      Time-series activity unavailable
                    </span>
                    <span className="mt-0.5 text-[11px] text-[var(--text-muted)]">
                      Requires at least 2 distinct timestamped audit buckets (currently {series.length}).
                    </span>
                  </div>
                );
              }
              return (
                <div className="h-40 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={series} margin={{ top: 6, right: 8, left: -20, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="time" tick={{ fontSize: 10, fill: "#64748B" }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 10, fill: "#64748B" }} />
                      <Tooltip />
                      <Area
                        type="monotone"
                        dataKey="events"
                        stroke="#2563EB"
                        fill="#DBEAFE"
                        strokeWidth={2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              );
            })()}
          </div>

          <div className="rounded-[6px] border border-[var(--border-subtle)] bg-[var(--bg-primary)] p-4 lg:col-span-4">
            <div className="mb-2 flex items-center justify-between">
              <h2 className="text-[13px] font-semibold text-[var(--text-primary)]">
                Governance Decisions
              </h2>
              <Link
                href="/governance"
                className="text-[12px] font-medium text-[var(--accent-interactive)] hover:underline"
              >
                Queue →
              </Link>
            </div>
            {(() => {
              const approvals = approvalsQ.data ?? [];
              if (approvals.length === 0) {
                return (
                  <div className="flex h-40 flex-col items-center justify-center rounded border border-dashed border-[var(--border-subtle)] bg-[var(--bg-secondary)] px-4 text-center">
                    <span className="text-[12px] font-medium text-[var(--text-secondary)]">
                      No governance decisions recorded
                    </span>
                    <span className="mt-0.5 text-[11px] text-[var(--text-muted)]">
                      Run an investigation to generate approval records.
                    </span>
                  </div>
                );
              }
              const counts = new Map<string, number>();
              for (const a of approvals) {
                const key = (a.approval_status || "PENDING").toUpperCase();
                counts.set(key, (counts.get(key) ?? 0) + 1);
              }
              const data = Array.from(counts.entries()).map(([status, count]) => ({
                status,
                count,
              }));
              return (
                <div className="h-40 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data} margin={{ top: 6, right: 8, left: -20, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="status" tick={{ fontSize: 10, fill: "#64748B" }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 10, fill: "#64748B" }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#2563EB" radius={[3, 3, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              );
            })()}
          </div>
        </div>

        {/* Row 3: 12-Column Operational Analytics */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          {/* Left (7 cols): Priority Findings Table */}
          <div className="rounded-[6px] border border-[var(--border-subtle)] bg-[var(--bg-primary)] p-4 lg:col-span-7">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-[13px] font-semibold text-[var(--text-primary)]">
                Priority Findings
              </h2>
              <Link
                href="/findings"
                className="text-[12px] font-medium text-[var(--accent-interactive)] hover:underline"
              >
                View all ({filteredFindings.length}) →
              </Link>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[12px]">
                <thead>
                  <tr className="border-b border-[var(--border-subtle)] text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
                    <th className="py-2 pr-3">Finding</th>
                    <th className="py-2 pr-3">Source</th>
                    <th className="py-2 pr-3">Resource</th>
                    <th className="py-2 pr-3">Severity</th>
                    <th className="py-2 text-right">Risk</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-subtle)]">
                  {priorityFindings.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="py-6 text-center text-[var(--text-muted)]">
                        No findings match the active filters.
                      </td>
                    </tr>
                  ) : (
                    priorityFindings.map((f) => (
                      <tr key={f.finding_id} className="h-9 hover:bg-[var(--bg-secondary)]">
                        <td className="py-1.5 pr-3 font-medium text-[var(--text-primary)]">
                          <span className="inline-flex items-center gap-1.5">
                            <ShieldAlert className="h-3.5 w-3.5 text-[var(--text-muted)]" />
                            {f.finding_type}
                          </span>
                        </td>
                        <td className="py-1.5 pr-3 font-mono text-[11px] text-[var(--text-secondary)]">
                          {f.source}
                        </td>
                        <td className="py-1.5 pr-3 font-mono text-[11px] text-[var(--text-secondary)]">
                          {f.resource_id}
                        </td>
                        <td className="py-1.5 pr-3">
                          <SeverityIndicator value={f.severity} />
                        </td>
                        <td className="py-1.5 text-right font-mono font-medium text-[var(--text-primary)]">
                          {f.risk_score != null ? f.risk_score.toFixed(1) : "—"}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Right (5 cols): Governance & Audit Summary */}
          <div className="rounded-[6px] border border-[var(--border-subtle)] bg-[var(--bg-primary)] p-4 lg:col-span-5">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-[13px] font-semibold text-[var(--text-primary)]">
                Governance &amp; Audit Trail
              </h2>
              <Link
                href="/governance"
                className="text-[12px] font-medium text-[var(--accent-interactive)] hover:underline"
              >
                Review Queue →
              </Link>
            </div>
            <div className="mb-3 grid grid-cols-3 gap-2 text-center">
              <div className="rounded border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-2">
                <div className="text-[11px] text-[var(--text-muted)]">Pending</div>
                <div className="font-mono text-[18px] font-semibold text-[var(--sev-high)]">
                  {pendingApprovals}
                </div>
              </div>
              <div className="rounded border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-2">
                <div className="text-[11px] text-[var(--text-muted)]">Total Decisions</div>
                <div className="font-mono text-[18px] font-semibold text-[var(--text-primary)]">
                  {approvals.length}
                </div>
              </div>
              <div className="rounded border border-[var(--border-subtle)] bg-[var(--bg-secondary)] p-2">
                <div className="text-[11px] text-[var(--text-muted)]">Audit Events</div>
                <div className="font-mono text-[18px] font-semibold text-[var(--text-primary)]">
                  {audit.length}
                </div>
              </div>
            </div>
            <div className="space-y-1.5 text-[12px]">
              {audit.slice(0, 4).map((ev) => (
                <div
                  key={ev.event_id}
                  className="flex items-center justify-between rounded border border-[var(--border-subtle)] bg-[var(--bg-secondary)] px-2.5 py-1.5"
                >
                  <span className="truncate font-mono text-[11px] text-[var(--text-primary)]">
                    {ev.action}
                  </span>
                  <span className="ml-2 shrink-0 font-mono text-[11px] text-[var(--text-muted)]">
                    {ev.actor}
                  </span>
                </div>
              ))}
              {audit.length === 0 && (
                <p className="py-4 text-center text-[var(--text-muted)]">
                  No audit events recorded yet.
                </p>
              )}
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
