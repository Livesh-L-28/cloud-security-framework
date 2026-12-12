"use client";

import { useState } from "react";

export function TechnicalJsonViewer({
  data,
  label = "Technical JSON",
}: {
  data: unknown;
  label?: string;
}) {
  const [open, setOpen] = useState(false);

  return (
    <div className="text-xs">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="text-[var(--accent-interactive)] hover:underline font-mono text-[11px]"
      >
        {open ? `Hide ${label}` : `Inspect ${label}`}
      </button>
      {open && (
        <pre className="mt-2 p-2.5 rounded-[4px] border border-[var(--border-subtle)] bg-[var(--bg-canvas)] overflow-x-auto font-mono text-[11px] text-[var(--text-secondary)]">
          {JSON.stringify(data, null, 2)}
        </pre>
      )}
    </div>
  );
}
