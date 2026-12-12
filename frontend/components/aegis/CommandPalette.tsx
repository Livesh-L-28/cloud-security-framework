"use client";

import { Search } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

const COMMANDS = [
  { label: "Security Command Center", href: "/", group: "Workspace" },
  { label: "Security Findings Console", href: "/findings", group: "Workspace" },
  { label: "Incident Investigation", href: "/incidents", group: "Workspace" },
  { label: "Cloud Security (AWS)", href: "/cloud", group: "Sources" },
  { label: "API Security", href: "/api-security", group: "Sources" },
  { label: "AI Intelligence Studio", href: "/investigations", group: "AI" },
  { label: "Threat Graph Explorer", href: "/knowledge-graph", group: "AI" },
  { label: "Governance Decision Center", href: "/governance", group: "Governance" },
  { label: "Security Audit Explorer", href: "/audit", group: "Governance" },
  { label: "System Settings", href: "/settings", group: "Admin" },
];

export function CommandPalette() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const router = useRouter();

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((prev) => !prev);
      } else if (e.key === "Escape") {
        setOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  if (!open) return null;

  const filtered = COMMANDS.filter((c) =>
    c.label.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div
      className="fixed inset-0 z-50 bg-black/60 flex items-start justify-center pt-24 px-4"
      onClick={() => setOpen(false)}
    >
      <div
        className="w-full max-w-lg rounded-[4px] border border-[var(--border-subtle)] bg-[var(--bg-primary)] shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2 px-3 py-2.5 border-b border-[var(--border-subtle)]">
          <Search className="w-4 h-4 text-[var(--text-muted)]" />
          <input
            autoFocus
            type="text"
            placeholder="Jump to workspace, findings, incidents, governance..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="w-full bg-transparent text-xs text-[var(--text-primary)] focus:outline-none"
          />
          <kbd className="text-[10px] font-mono px-1.5 py-0.5 rounded border border-[var(--border-subtle)] text-[var(--text-muted)]">
            ESC
          </kbd>
        </div>
        <div className="max-h-72 overflow-y-auto divide-y divide-[var(--border-subtle)]">
          {filtered.length === 0 ? (
            <div className="p-4 text-xs text-[var(--text-muted)] text-center">
              No matching commands.
            </div>
          ) : (
            filtered.map((cmd) => (
              <button
                key={cmd.href}
                onClick={() => {
                  router.push(cmd.href);
                  setOpen(false);
                  setQuery("");
                }}
                className="w-full px-3 py-2 text-left text-xs hover:bg-[var(--bg-elevated)] flex items-center justify-between"
              >
                <span>{cmd.label}</span>
                <span className="text-[10px] font-mono text-[var(--text-muted)]">
                  {cmd.group}
                </span>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
