"use client";

export function SeverityBadge({ value }: { value: string }) {
  const upper = value.toUpperCase();
  const styles: Record<string, string> = {
    CRITICAL: "border-red-500/40 bg-red-500/10 text-red-400",
    HIGH: "border-orange-500/40 bg-orange-500/10 text-orange-400",
    MEDIUM: "border-yellow-500/40 bg-yellow-500/10 text-yellow-400",
    LOW: "border-green-500/40 bg-green-500/10 text-green-400",
    APPROVED: "border-green-500/40 bg-green-500/10 text-green-400",
    REJECTED: "border-red-500/40 bg-red-500/10 text-red-400",
    PENDING: "border-yellow-500/40 bg-yellow-500/10 text-yellow-400",
    SUPPORTED: "border-green-500/40 bg-green-500/10 text-green-400",
    UNSUPPORTED: "border-orange-500/40 bg-orange-500/10 text-orange-400",
    CONTRADICTED: "border-red-500/40 bg-red-500/10 text-red-400",
    INSUFFICIENT_EVIDENCE: "border-slate-500/40 bg-slate-500/10 text-slate-300",
  };
  const cls = styles[upper] ?? "border-[#252D3A] bg-[#1A202C] text-[#98A2B3]";
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 text-[11px] font-medium font-mono rounded border ${cls}`}
    >
      {upper}
    </span>
  );
}
