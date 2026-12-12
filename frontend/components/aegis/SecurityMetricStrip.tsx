"use client";

export interface MetricItem {
  label: string;
  value: number | string;
  tone?: "critical" | "high" | "medium" | "low" | "neutral";
}

const TONE_MAP: Record<NonNullable<MetricItem["tone"]>, string> = {
  critical: "text-[#F04452]",
  high: "text-[#F79042]",
  medium: "text-[#E6B84A]",
  low: "text-[#39B982]",
  neutral: "text-[var(--text-primary)]",
};

export function SecurityMetricStrip({ items }: { items: MetricItem[] }) {
  return (
    <div className="grid grid-cols-2 md:grid-cols-5 border border-[var(--border-subtle)] bg-[var(--bg-primary)] rounded-[4px] divide-y md:divide-y-0 md:divide-x divide-[var(--border-subtle)]">
      {items.map((item) => (
        <div key={item.label} className="px-4 py-3">
          <div className="text-[11px] text-[var(--text-muted)] uppercase tracking-wider">
            {item.label}
          </div>
          <div
            className={`text-xl font-semibold tabular-nums mt-0.5 ${
              TONE_MAP[item.tone ?? "neutral"]
            }`}
          >
            {item.value}
          </div>
        </div>
      ))}
    </div>
  );
}
