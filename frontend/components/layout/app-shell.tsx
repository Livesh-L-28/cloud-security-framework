"use client";

import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  Bot,
  ChevronRight,
  Cloud,
  Command,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Network,
  PanelLeftClose,
  PanelLeftOpen,
  Scale,
  Search,
  Settings,
  ShieldAlert,
  Users,
  Webhook,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useMemo, useState } from "react";
import { AegisLogo, PRODUCT_NAME } from "@/components/ui/aegis-logo";
import { API_BASE } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  adminOnly?: boolean;
}

const NAV_SECTIONS: Array<{ title: string; items: NavItem[] }> = [
  {
    title: "Workspace",
    items: [
      { label: "Command Center", href: "/", icon: LayoutDashboard },
      { label: "Findings", href: "/findings", icon: ShieldAlert },
      { label: "Incidents", href: "/incidents", icon: AlertTriangle },
    ],
  },
  {
    title: "Security Sources",
    items: [
      { label: "Cloud Security", href: "/cloud", icon: Cloud },
      { label: "API Security", href: "/api-security", icon: Webhook },
    ],
  },
  {
    title: "AI Intelligence",
    items: [
      { label: "AI Studio", href: "/investigations", icon: Bot },
      { label: "Knowledge Graph", href: "/knowledge-graph", icon: Network },
    ],
  },
  {
    title: "Governance",
    items: [
      { label: "Approvals", href: "/governance", icon: Scale },
      { label: "Audit Trail", href: "/audit", icon: History },
    ],
  },
  {
    title: "Administration",
    items: [
      { label: "Users & Roles", href: "/users", icon: Users, adminOnly: true },
      { label: "Settings", href: "/settings", icon: Settings },
    ],
  },
];

export function AppShell({
  title,
  children,
  actions,
}: {
  title: string;
  children: ReactNode;
  actions?: ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const { session, ready, logout, isAdmin } = useAuth();
  const [collapsed, setCollapsed] = useState(() => {
    if (typeof window === "undefined") return false;
    try {
      return localStorage.getItem("aegis_sidebar_collapsed") === "true";
    } catch {
      return false;
    }
  });
  const [mobileOpen, setMobileOpen] = useState(false);
  const [cmdOpen, setCmdOpen] = useState(false);
  const [cmdQuery, setCmdQuery] = useState("");

  const toggleCollapsed = () => {
    setCollapsed((prev) => {
      const next = !prev;
      try {
        localStorage.setItem("aegis_sidebar_collapsed", String(next));
      } catch {
        // ignore
      }
      return next;
    });
  };

  useEffect(() => {
    if (ready && !session) {
      router.replace("/login");
    }
  }, [ready, session, router]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCmdOpen((o) => !o);
      } else if (e.key === "Escape") {
        setCmdOpen(false);
        setMobileOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const healthQuery = useQuery({
    queryKey: ["backend-health"],
    queryFn: async () => {
      const res = await fetch(`${API_BASE}/health`);
      if (!res.ok) throw new Error("Offline");
      return res.json() as Promise<{ status: string }>;
    },
    refetchInterval: 30000,
  });

  const visibleSections = useMemo(
    () =>
      NAV_SECTIONS.map((sec) => ({
        ...sec,
        items: sec.items.filter((item) => !item.adminOnly || isAdmin),
      })).filter((sec) => sec.items.length > 0),
    [isAdmin]
  );

  const activeSection = useMemo(() => {
    return (
      visibleSections.find((sec) =>
        sec.items.some((item) =>
          item.href === "/" ? pathname === "/" : pathname.startsWith(item.href)
        )
      ) ?? visibleSections[0]
    );
  }, [visibleSections, pathname]);

  const allNavItems = useMemo(
    () => visibleSections.flatMap((s) => s.items.map((i) => ({ ...i, section: s.title }))),
    [visibleSections]
  );

  const filteredCommands = useMemo(() => {
    const q = cmdQuery.trim().toLowerCase();
    if (!q) return allNavItems;
    return allNavItems.filter(
      (item) =>
        item.label.toLowerCase().includes(q) ||
        item.section.toLowerCase().includes(q) ||
        item.href.toLowerCase().includes(q)
    );
  }, [allNavItems, cmdQuery]);

  if (!ready || !session) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[var(--bg-secondary)] text-[13px] text-[var(--text-muted)]">
        Authenticating workspace…
      </div>
    );
  }

  const isOnline = healthQuery.isSuccess && !healthQuery.isError;

  const renderSidebarContent = (isMobile = false) => {
    const isNarrow = !isMobile && collapsed;
    return (
      <div className="flex h-full flex-col bg-[#0F172A] text-slate-200 select-none">
        {/* Brand */}
        <div className="flex h-12 items-center justify-between border-b border-slate-800 px-3">
          <Link href="/" className="flex items-center gap-2.5 overflow-hidden">
            <AegisLogo size={24} />
            {!isNarrow && (
              <div className="flex flex-col leading-none">
                <span className="text-[13px] font-semibold tracking-wide text-white">
                  {PRODUCT_NAME}
                </span>
                <span className="text-[10px] text-slate-400">Security Ops</span>
              </div>
            )}
          </Link>
          {isMobile ? (
            <button
              onClick={() => setMobileOpen(false)}
              className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
              aria-label="Close navigation"
            >
              <X className="h-4 w-4" />
            </button>
          ) : (
            <button
              onClick={toggleCollapsed}
              className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            >
              {collapsed ? (
                <PanelLeftOpen className="h-4 w-4" />
              ) : (
                <PanelLeftClose className="h-4 w-4" />
              )}
            </button>
          )}
        </div>

        {/* Navigation */}
        <nav className="flex-1 overflow-y-auto px-2 py-3 space-y-4">
          {visibleSections.map((section) => (
            <div key={section.title}>
              {!isNarrow && (
                <div className="mb-1 px-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                  {section.title}
                </div>
              )}
              <div className="space-y-0.5">
                {section.items.map((item) => {
                  const active =
                    item.href === "/"
                      ? pathname === "/"
                      : pathname.startsWith(item.href);
                  const Icon = item.icon;
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setMobileOpen(false)}
                      title={isNarrow ? item.label : undefined}
                      className={`flex items-center gap-2.5 rounded-[5px] px-2.5 py-1.5 text-[12px] font-medium transition-colors ${
                        active
                          ? "bg-blue-600/20 text-blue-400 border-l-2 border-blue-500"
                          : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                      } ${isNarrow ? "justify-center px-0" : ""}`}
                    >
                      <Icon className="h-4 w-4 shrink-0" />
                      {!isNarrow && <span className="truncate">{item.label}</span>}
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        {/* Footer */}
        <div className="border-t border-slate-800 p-2.5">
          {!isNarrow ? (
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <div className="truncate text-[12px] font-medium text-white">
                  {session.username}
                </div>
                <div className="text-[10px] uppercase tracking-wider text-slate-400">
                  {session.role}
                </div>
              </div>
              <button
                onClick={logout}
                className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
                title="Sign out"
                aria-label="Sign out"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <button
              onClick={logout}
              className="flex w-full items-center justify-center rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
              title="Sign out"
              aria-label="Sign out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="flex min-h-screen bg-[var(--bg-secondary)] text-[var(--text-primary)]">
      {/* Desktop Rail / Sidebar */}
      <aside
        className={`hidden shrink-0 border-r border-slate-800 transition-all duration-150 lg:block ${
          collapsed ? "w-14" : "w-[212px]"
        }`}
      >
        <div className="sticky top-0 h-screen">{renderSidebarContent(false)}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/50"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 h-full w-60">{renderSidebarContent(true)}</aside>
        </div>
      )}

      {/* Main Content Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Compact Global Header */}
        <header className="sticky top-0 z-30 border-b border-[var(--border-subtle)] bg-[var(--bg-primary)]">
          <div className="flex h-12 items-center justify-between gap-3 px-4">
            <div className="flex min-w-0 items-center gap-2.5">
              <button
                onClick={() => setMobileOpen(true)}
                className="rounded p-1 text-[var(--text-secondary)] hover:bg-[var(--bg-secondary)] lg:hidden"
                aria-label="Open navigation"
              >
                <Menu className="h-4 w-4" />
              </button>
              <nav className="flex items-center gap-1.5 text-[12px] text-[var(--text-muted)]">
                <span className="font-medium text-[var(--text-secondary)]">AEGIS</span>
                {activeSection && (
                  <>
                    <ChevronRight className="h-3.5 w-3.5" />
                    <span className="hidden sm:inline">{activeSection.title}</span>
                  </>
                )}
                <ChevronRight className="h-3.5 w-3.5" />
                <span className="truncate font-semibold text-[var(--text-primary)]">
                  {title}
                </span>
              </nav>
            </div>

            <div className="flex items-center gap-2.5">
              {/* Global Search / Command Palette Trigger */}
              <button
                onClick={() => setCmdOpen(true)}
                className="flex h-7 items-center gap-2 rounded-[5px] border border-[var(--border-subtle)] bg-[var(--bg-secondary)] px-2.5 text-[12px] text-[var(--text-muted)] hover:border-[var(--border-strong)] hover:text-[var(--text-primary)]"
              >
                <Search className="h-3.5 w-3.5" />
                <span className="hidden md:inline">Search or jump to…</span>
                <kbd className="hidden rounded border border-[var(--border-subtle)] bg-[var(--bg-primary)] px-1 font-mono text-[10px] md:inline">
                  ⌘K
                </kbd>
              </button>

              {/* Environment & Integration Status */}
              <div
                className={`hidden items-center gap-1.5 rounded-full border px-2 py-0.5 text-[11px] font-medium sm:inline-flex ${
                  isOnline
                    ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                    : "border-rose-200 bg-rose-50 text-rose-700"
                }`}
                title={`Backend API: ${API_BASE}`}
              >
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    isOnline ? "bg-emerald-500" : "bg-rose-500"
                  }`}
                />
                {isOnline ? "API Online" : "API Offline"}
              </div>

              {actions}
            </div>
          </div>

          {/* Contextual Horizontal Module Tabs */}
          {activeSection && activeSection.items.length > 1 && (
            <div className="flex items-center gap-1 overflow-x-auto border-t border-[var(--border-subtle)] bg-[var(--bg-secondary)]/60 px-4">
              {activeSection.items.map((tab) => {
                const active =
                  tab.href === "/"
                    ? pathname === "/"
                    : pathname.startsWith(tab.href);
                return (
                  <Link
                    key={tab.href}
                    href={tab.href}
                    className={`whitespace-nowrap border-b-2 px-3 py-1.5 text-[12px] font-medium transition-colors ${
                      active
                        ? "border-[var(--accent-interactive)] text-[var(--accent-interactive)]"
                        : "border-transparent text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                    }`}
                  >
                    {tab.label}
                  </Link>
                );
              })}
            </div>
          )}
        </header>

        {/* Page Body */}
        <main className="flex-1 p-4 md:p-5">{children}</main>
      </div>

      {/* Cmd+K Command Palette */}
      {cmdOpen && (
        <div
          className="fixed inset-0 z-50 flex items-start justify-center bg-slate-900/40 pt-20 px-4"
          onClick={() => setCmdOpen(false)}
        >
          <div
            className="w-full max-w-lg overflow-hidden rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-primary)] shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-2 border-b border-[var(--border-subtle)] px-3 py-2.5">
              <Command className="h-4 w-4 text-[var(--text-muted)]" />
              <input
                autoFocus
                value={cmdQuery}
                onChange={(e) => setCmdQuery(e.target.value)}
                placeholder="Jump to module, page, or workspace…"
                className="w-full bg-transparent text-[13px] text-[var(--text-primary)] outline-none placeholder:text-[var(--text-muted)]"
              />
              <button
                onClick={() => setCmdOpen(false)}
                className="rounded px-1.5 py-0.5 font-mono text-[10px] text-[var(--text-muted)] hover:bg-[var(--bg-secondary)]"
              >
                ESC
              </button>
            </div>
            <div className="max-h-72 overflow-y-auto p-1.5">
              {filteredCommands.length === 0 ? (
                <div className="py-6 text-center text-[12px] text-[var(--text-muted)]">
                  No matching destinations.
                </div>
              ) : (
                filteredCommands.map((item) => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={item.href}
                      onClick={() => {
                        setCmdOpen(false);
                        setCmdQuery("");
                        router.push(item.href);
                      }}
                      className="flex w-full items-center justify-between rounded-[5px] px-3 py-2 text-left text-[12px] hover:bg-[var(--bg-secondary)]"
                    >
                      <span className="flex items-center gap-2.5 font-medium text-[var(--text-primary)]">
                        <Icon className="h-4 w-4 text-[var(--text-muted)]" />
                        {item.label}
                      </span>
                      <span className="text-[11px] text-[var(--text-muted)]">
                        {item.section}
                      </span>
                    </button>
                  );
                })
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
