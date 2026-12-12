"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ColumnDef,
  flexRender,
  getCoreRowModel,
  PaginationState,
  SortingState,
  useReactTable,
  VisibilityState,
} from "@tanstack/react-table";
import { ArrowUpDown, Play, RotateCcw, Search, X } from "lucide-react";
import { useMemo, useState } from "react";
import { RiskContributionBar } from "@/components/aegis/RiskContributionBar";
import { SeverityIndicator } from "@/components/aegis/SeverityIndicator";
import { TechnicalJsonViewer } from "@/components/aegis/TechnicalJsonViewer";
import { AppShell } from "@/components/layout/app-shell";
import { api, Finding } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function FindingsPage() {
  const { session, canAnalyze } = useAuth();
  const token = session?.token ?? "";
  const queryClient = useQueryClient();

  const [search, setSearch] = useState("");
  const [sourceFilter, setSourceFilter] = useState<"ALL" | "AWS" | "API">("ALL");
  const [severityFilter, setSeverityFilter] = useState<string>("ALL");
  const [pagination, setPagination] = useState<PaginationState>({ pageIndex: 0, pageSize: 10 });
  const [sorting, setSorting] = useState<SortingState>([]);
  const [columnVisibility, setColumnVisibility] = useState<VisibilityState>({});
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const filters = {
    limit: pagination.pageSize,
    offset: pagination.pageIndex * pagination.pageSize,
    source: sourceFilter,
    severity: severityFilter,
    search: search.slice(0, 256),
    sort: sorting.length ? (sorting[0].desc ? "risk_desc" : "risk_asc") : "newest",
  };
  const findingsQ = useQuery({
    queryKey: ["findings", filters],
    queryFn: () => api.pageFindings(token, filters),
    enabled: Boolean(token),
  });

  const detailQ = useQuery({
    queryKey: ["finding-detail", selectedId],
    queryFn: () => api.getFindingDetail(token, selectedId!),
    enabled: Boolean(token && selectedId),
  });

  const analyzeMut = useMutation({
    mutationFn: () => api.runAnalyze(token),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["findings"] });
      if (selectedId) {
        void queryClient.invalidateQueries({
          queryKey: ["finding-detail", selectedId],
        });
      }
    },
  });

  const columns = useMemo<ColumnDef<Finding>[]>(
    () => [
      {
        accessorKey: "severity",
        header: "Severity",
        cell: ({ row }) => <SeverityIndicator value={row.original.severity} />,
      },
      {
        accessorKey: "finding_id",
        header: "Finding ID",
        cell: ({ row }) => (
          <span className="font-mono text-xs">
            {row.original.finding_id}
            {row.original.is_synthetic && (
              <span className="ml-1.5 text-[10px] px-1 py-0.5 rounded border border-amber-500/40 text-amber-300">
                SYNTH
              </span>
            )}
          </span>
        ),
      },
      { accessorKey: "finding_type", header: "Finding Type" },
      { accessorKey: "source", header: "Source" },
      {
        accessorKey: "resource_id",
        header: "Resource",
        cell: ({ row }) => (
          <span className="font-mono text-xs">
            {row.original.resource_type}: {row.original.resource_id}
          </span>
        ),
      },
      {
        accessorKey: "risk_score",
        header: ({ column }) => (
          <button
            onClick={() => column.toggleSorting(column.getIsSorted() === "asc")}
            className="flex items-center gap-1"
          >
            Risk Score <ArrowUpDown className="w-3 h-3" />
          </button>
        ),
        cell: ({ row }) => (
          <span className="font-mono tabular-nums">
            {row.original.risk_score ?? "—"}
          </span>
        ),
      },
      {
        accessorKey: "confidence",
        header: "Confidence",
        cell: ({ row }) => (
          <span className="font-mono tabular-nums">
            {(row.original.confidence * 100).toFixed(0)}%
          </span>
        ),
      },
      {
        accessorKey: "timestamp",
        header: "Timestamp",
        cell: ({ row }) => (
          <span className="font-mono text-xs text-[var(--text-muted)]">
            {new Date(row.original.timestamp).toISOString().slice(0, 19)}Z
          </span>
        ),
      },
    ],
    []
  );

  const table = useReactTable({
    data: findingsQ.data?.items ?? [],
    columns,
    state: { sorting, columnVisibility, pagination },
    rowCount: findingsQ.data?.total ?? 0,
    manualPagination: true,
    manualSorting: true,
    onPaginationChange: setPagination,
    onSortingChange: (update) => {
      setSorting(update);
      setPagination((page) => ({ ...page, pageIndex: 0 }));
    },
    onColumnVisibilityChange: setColumnVisibility,
    getCoreRowModel: getCoreRowModel(),
  });

  const resetFilters = () => {
    setSearch("");
    setSourceFilter("ALL");
    setSeverityFilter("ALL");
    setSorting([]);
    table.setPageIndex(0);
  };

  return (
    <AppShell
      title="Security Findings"
      actions={
        canAnalyze ? (
          <button
            onClick={() => analyzeMut.mutate()}
            disabled={analyzeMut.isPending}
            className="flex items-center gap-1.5 px-3 py-1 rounded bg-[#4C8DFF] hover:bg-[#3B7AE8] text-white text-xs font-medium disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" />
            {analyzeMut.isPending ? "Analyzing..." : "Analyze All"}
          </button>
        ) : null
      }
    >
      <div className="space-y-4">
        <div className="flex flex-wrap items-center gap-2 p-3 rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)]">
          <div className="relative flex-1 min-w-0 basis-[200px]">
            <Search className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-[var(--text-muted)]" />
            <input
              type="text"
              placeholder="Search finding ID, resource, or type..."
              value={search}
              onChange={(e) => { setSearch(e.target.value); table.setPageIndex(0); }}
              className="w-full pl-8 pr-3 py-1.5 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)] text-xs"
            />
          </div>

          <select
            value={sourceFilter}
            onChange={(e) => {
              setSourceFilter(e.target.value as "ALL" | "AWS" | "API");
              table.setPageIndex(0);
            }}
            className="px-2.5 py-1.5 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)] text-xs"
          >
            <option value="ALL">All Sources</option>
            <option value="AWS">AWS</option>
            <option value="API">API</option>
          </select>

          <select
            value={severityFilter}
            onChange={(e) => { setSeverityFilter(e.target.value); table.setPageIndex(0); }}
            className="px-2.5 py-1.5 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)] text-xs"
          >
            <option value="ALL">All Severities</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>

          <button
            onClick={resetFilters}
            className="flex items-center gap-1 px-2.5 py-1.5 rounded border border-[var(--border-subtle)] hover:bg-[var(--bg-elevated)] text-xs text-[var(--text-secondary)]"
          >
            <RotateCcw className="w-3 h-3" /> Reset
          </button>
        </div>

        <div className="rounded border border-[var(--border-subtle)] bg-[var(--bg-surface)] overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead className="border-b border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-[var(--text-secondary)]">
              {table.getHeaderGroups().map((hg) => (
                <tr key={hg.id}>
                  {hg.headers.map((header) => (
                    <th key={header.id} className="px-3 py-2.5 font-medium">
                      {header.isPlaceholder
                        ? null
                        : flexRender(
                            header.column.columnDef.header,
                            header.getContext()
                          )}
                    </th>
                  ))}
                </tr>
              ))}
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {table.getRowModel().rows.length === 0 ? (
                <tr>
                  <td
                    colSpan={columns.length}
                    className="px-3 py-6 text-center text-[var(--text-muted)]"
                  >
                    No findings match the current filters.
                  </td>
                </tr>
              ) : (
                table.getRowModel().rows.map((row) => (
                  <tr
                    key={row.id}
                    onClick={() => setSelectedId(row.original.finding_id)}
                    className="cursor-pointer hover:bg-[var(--bg-elevated)]/60"
                  >
                    {row.getVisibleCells().map((cell) => (
                      <td key={cell.id} className="px-3 py-2.5">
                        {flexRender(
                          cell.column.columnDef.cell,
                          cell.getContext()
                        )}
                      </td>
                    ))}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="flex items-center justify-between text-xs text-[var(--text-secondary)]">
          <span>
            Showing {table.getRowModel().rows.length} of {findingsQ.data?.total ?? 0}{" "}
            findings
          </span>
          <div className="flex gap-2">
            <button
              onClick={() => table.previousPage()}
              disabled={!table.getCanPreviousPage()}
              className="px-2.5 py-1 rounded border border-[var(--border-subtle)] disabled:opacity-40"
            >
              Previous
            </button>
            <button
              onClick={() => table.nextPage()}
              disabled={!table.getCanNextPage()}
              className="px-2.5 py-1 rounded border border-[var(--border-subtle)] disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      </div>

      {selectedId && (
        <div className="fixed inset-y-0 right-0 w-full max-w-lg border-l border-[var(--border-subtle)] bg-[var(--bg-surface)] z-50 flex flex-col shadow-2xl">
          <div className="h-14 px-4 border-b border-[var(--border-subtle)] flex items-center justify-between">
            <span className="font-mono text-sm font-semibold min-w-0 truncate">{selectedId}</span>
            <button
              onClick={() => setSelectedId(null)}
              aria-label="Close drawer"
              className="p-1 rounded hover:bg-[var(--bg-elevated)]"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4 text-xs">
            {detailQ.isLoading && (
              <p className="text-[var(--text-muted)]">Loading finding details...</p>
            )}
            {detailQ.data && (
              <>
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <SeverityIndicator value={detailQ.data.finding.severity} />
                    <span className="font-mono text-[var(--text-secondary)]">
                      {detailQ.data.finding.source} •{" "}
                      {detailQ.data.finding.resource_type}
                    </span>
                  </div>
                  <p className="text-sm text-[var(--text-primary)] pt-1">
                    {detailQ.data.finding.description}
                  </p>
                </div>

                <RiskContributionBar
                  score={detailQ.data.finding.risk_score}
                  level={detailQ.data.finding.risk_level}
                />

                {detailQ.data.analysis ? (
                  <div className="p-3 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)] space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold">AI Investigation</span>
                      <SeverityIndicator
                        value={detailQ.data.analysis.investigation_status}
                      />
                    </div>
                    <p>{detailQ.data.analysis.summary}</p>
                    {detailQ.data.analysis.verification_passed &&
                      detailQ.data.analysis.recommendations.length > 0 && (
                      <ul className="list-disc pl-4 space-y-1 text-[var(--text-secondary)]">
                        {detailQ.data.analysis.recommendations.map((r, i) => (
                          <li key={i}>{r}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                ) : (
                  <div className="p-3 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)] text-[var(--text-muted)]">
                    No AI investigation recorded yet. Run Analyze All to generate
                    grounded analysis.
                  </div>
                )}

                {detailQ.data.governance && (
                  <div className="p-3 rounded border border-[var(--border-subtle)] bg-[var(--bg-main)] space-y-1">
                    <div className="font-semibold">
                      Governance: {detailQ.data.governance.action_recommended}
                    </div>
                    <p className="text-[var(--text-secondary)]">
                      {detailQ.data.governance.policy_reason}
                    </p>
                  </div>
                )}

                <TechnicalJsonViewer data={detailQ.data} />
              </>
            )}
          </div>
        </div>
      )}
    </AppShell>
  );
}
