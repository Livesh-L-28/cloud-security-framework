"use client";

export function RiskContributionBar({
  score,
  level,
}: {
  score: number | null;
  level: string | null;
}) {
  const val = Math.min(Math.max(score ?? 0, 0), 100);
  const barColor =
    val >= 75
      ? "bg-[#F04452]"
      : val >= 50
        ? "bg-[#F79042]"
        : val >= 30
          ? "bg-[#E6B84A]"
          : "bg-[#39B982]";

  return (
    <div className="p-3 rounded-[4px] border border-[var(--border-subtle)] bg-[var(--bg-canvas)] space-y-2 text-xs">
      <div className="flex items-center justify-between">
        <span className="text-[var(--text-secondary)] font-medium">
          Explainable Risk Score (Project Heuristic, Not CVSS)
        </span>
        <span className="font-mono font-semibold tabular-nums">
          {score ?? "—"} ({level ?? "N/A"})
        </span>
      </div>
      <div className="w-full h-1.5 rounded-[2px] bg-[var(--bg-elevated)] overflow-hidden">
        <div className={`h-full ${barColor}`} style={{ width: `${val}%` }} />
      </div>
      <div className="text-[11px] font-mono text-[var(--text-muted)]">
        0.4×Severity + 0.3×Exposure + 0.2×Impact + 0.1×Confidence
      </div>
    </div>
  );
}
