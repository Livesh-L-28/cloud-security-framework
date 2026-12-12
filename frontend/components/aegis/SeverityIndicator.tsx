"use client";

export function SeverityIndicator({ value }: { value: string }) {
  const upper = value.toUpperCase();
  const styles: Record<string, string> = {
    CRITICAL: "border-[#F04452]/40 bg-[#F04452]/10 text-[#F04452]",
    HIGH: "border-[#F79042]/40 bg-[#F79042]/10 text-[#F79042]",
    MEDIUM: "border-[#E6B84A]/40 bg-[#E6B84A]/10 text-[#E6B84A]",
    LOW: "border-[#39B982]/40 bg-[#39B982]/10 text-[#39B982]",
    APPROVED: "border-[#39B982]/40 bg-[#39B982]/10 text-[#39B982]",
    REJECTED: "border-[#F04452]/40 bg-[#F04452]/10 text-[#F04452]",
    PENDING: "border-[#E6B84A]/40 bg-[#E6B84A]/10 text-[#E6B84A]",
    SUPPORTED: "border-[#39B982]/40 bg-[#39B982]/10 text-[#39B982]",
    UNSUPPORTED: "border-[#F79042]/40 bg-[#F79042]/10 text-[#F79042]",
    CONTRADICTED: "border-[#F04452]/40 bg-[#F04452]/10 text-[#F04452]",
    INSUFFICIENT_EVIDENCE:
      "border-[var(--border-subtle)] bg-[var(--bg-secondary)] text-[var(--text-secondary)]",
  };
  const cls =
    styles[upper] ??
    "border-[var(--border-subtle)] bg-[var(--bg-secondary)] text-[var(--text-secondary)]";
  return (
    <span
      className={`inline-flex items-center px-1.5 py-0.5 text-[10px] font-medium font-mono rounded-[3px] border ${cls}`}
    >
      {upper}
    </span>
  );
}
