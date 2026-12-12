"use client";

import { useQuery } from "@tanstack/react-query";
import {
  Background,
  Controls,
  Edge,
  Node,
  ReactFlow,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useMemo } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function KnowledgeGraphPage() {
  const { session } = useAuth();
  const token = session?.token ?? "";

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

  const { nodes, edges } = useMemo(() => {
    const fList = findingsQ.data ?? [];
    const iList = incidentsQ.data ?? [];
    const n: Node[] = [];
    const e: Edge[] = [];
    const seen = new Set<string>();

    fList.forEach((f, idx) => {
      const fNodeId = `finding:${f.finding_id}`;
      const rNodeId = `resource:${f.resource_id}`;
      if (!seen.has(fNodeId)) {
        seen.add(fNodeId);
        n.push({
          id: fNodeId,
          position: { x: 40, y: idx * 90 },
          data: { label: `${f.finding_id} (${f.severity})` },
          style: {
            background: "#141923",
            color: "#E6EAF0",
            border: "1px solid #4C8DFF",
            fontSize: 11,
          },
        });
      }
      if (!seen.has(rNodeId)) {
        seen.add(rNodeId);
        n.push({
          id: rNodeId,
          position: { x: 320, y: idx * 90 },
          data: { label: `${f.resource_type}: ${f.resource_id}` },
          style: {
            background: "#1A202C",
            color: "#E6EAF0",
            border: "1px solid #252D3A",
            fontSize: 11,
          },
        });
      }
      e.push({
        id: `e-${fNodeId}-${rNodeId}`,
        source: fNodeId,
        target: rNodeId,
        label: "AFFECTS",
        style: { stroke: "#667085" },
      });
    });

    iList.forEach((inc, idx) => {
      const incId = `incident:${inc.incident_id}`;
      n.push({
        id: incId,
        position: { x: 600, y: idx * 120 },
        data: { label: `${inc.incident_id} (${inc.incident_status})` },
        style: {
          background: "#141923",
          color: "#F97316",
          border: "1px solid #F97316",
          fontSize: 11,
        },
      });
      inc.related_finding_ids.forEach((fid) => {
        if (!seen.has(`finding:${fid}`)) return;
        e.push({
          id: `e-${fid}-${incId}`,
          source: `finding:${fid}`,
          target: incId,
          label: "RELATED_TO",
          style: { stroke: "#F97316" },
        });
      });
    });

    return { nodes: n, edges: e };
  }, [findingsQ.data, incidentsQ.data]);

  return (
    <AppShell title="Security Knowledge Graph">
      <div className="space-y-3 h-[calc(100vh-8rem)] flex flex-col">
        <div className="text-xs text-[var(--text-secondary)]">
          Relationships among the latest 100 findings and their correlated incidents.
        </div>
        <div className="flex-1 rounded border border-[var(--border-subtle)] bg-[#0B0E14]">
          {nodes.length === 0 ? (
            <div className="h-full flex items-center justify-center text-xs text-[var(--text-muted)]">
              No graph entities available yet.
            </div>
          ) : (
            <ReactFlow nodes={nodes} edges={edges} fitView>
              <Background color="#252D3A" gap={20} />
              <Controls />
            </ReactFlow>
          )}
        </div>
      </div>
    </AppShell>
  );
}
