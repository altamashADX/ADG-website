"use client";

import { useEffect, useMemo, useState } from "react";
import { DEMO_TENDER_RECORDS, type DemoTenderRecord } from "@/lib/demo-data";
import { getModuleById } from "@/lib/modules";
import {
  useWorkspace,
  type InspectorRecord,
} from "@/components/shell/WorkspaceContext";
import { DataTable, type DataTableColumn } from "@/components/ui/DataTable";
import { FilterToolbar } from "@/components/ui/FilterToolbar";
import { ModuleBadge } from "@/components/ui/ModuleBadge";
import { ProgressIndicator } from "@/components/ui/ProgressIndicator";
import { DemoNotice } from "@/components/ui/StateView";
import { StatusBadge } from "@/components/ui/StatusBadge";

function toTenderInspector(t: DemoTenderRecord): InspectorRecord {
  return {
    id: t.id,
    code: t.code,
    title: t.title,
    subtitle: `${t.authority} · Cutoff: ${t.submissionWindow}`,
    moduleId: "government-tenders",
    status: t.status,
    isDemo: true,
    sections: [
      {
        heading: "Bid Compliance Summary (Demo)",
        fields: [
          { label: "Tender Ref", value: t.code, mono: true },
          { label: "Authority", value: t.authority },
          { label: "Submission Window", value: t.submissionWindow, mono: true },
          { label: "Compliance Score", value: `${t.compliancePct}%`, mono: true },
        ],
      },
    ],
    notes: t.checklistSummary,
    futureActions: [
      { id: "verify-emd", label: "Verify Security Instrument" },
      { id: "submit-bid", label: "Lock Bid Dossier" },
    ],
  };
}

export function TendersWorkspace() {
  const mod = getModuleById("government-tenders");
  const {
    viewState,
    setViewState,
    openInspector,
    inspectorRecord,
    inspectParam,
  } = useWorkspace();

  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");

  useEffect(() => {
    if (!inspectParam) return;
    const match = DEMO_TENDER_RECORDS.find((t) => t.code === inspectParam);
    if (match) openInspector(toTenderInspector(match));
  }, [inspectParam, openInspector]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return DEMO_TENDER_RECORDS.filter((t) => {
      if (statusFilter !== "all" && t.status !== statusFilter) return false;
      if (!q) return true;
      return (
        t.code.toLowerCase().includes(q) ||
        t.authority.toLowerCase().includes(q) ||
        t.title.toLowerCase().includes(q)
      );
    });
  }, [query, statusFilter]);

  const columns: readonly DataTableColumn<DemoTenderRecord>[] = useMemo(
    () => [
      {
        key: "code",
        header: "Bid Ref",
        sortable: true,
        sortValue: (r) => r.code,
        render: (r) => (
          <span className="font-mono text-xs font-semibold text-adx-gold">
            {r.code}
          </span>
        ),
      },
      {
        key: "title",
        header: "Tender & Authority",
        sortable: true,
        sortValue: (r) => r.title,
        render: (r) => (
          <div>
            <p className="font-medium text-adx-primary">{r.title}</p>
            <p className="text-[11px] text-adx-secondary">{r.authority}</p>
          </div>
        ),
      },
      {
        key: "window",
        header: "Cutoff",
        render: (r) => (
          <span className="font-mono text-xs text-adx-primary">
            {r.submissionWindow}
          </span>
        ),
      },
      {
        key: "compliance",
        header: "Compliance",
        sortable: true,
        sortValue: (r) => r.compliancePct,
        render: (r) => (
          <div className="w-32">
            <ProgressIndicator
              value={r.compliancePct}
              moduleId="government-tenders"
              showValue
            />
          </div>
        ),
      },
      {
        key: "status",
        header: "Status",
        align: "right",
        render: (r) => <StatusBadge status={r.status} />,
      },
    ],
    [],
  );

  return (
    <div className="w-full">
      <section className="relative border-b border-adx-border bg-adx-card px-4 py-4 sm:px-6">
        <div
          style={{ backgroundColor: mod.color }}
          className="absolute inset-y-0 left-0 w-[3px]"
          aria-hidden="true"
        />
        <ModuleBadge moduleId="government-tenders" />
        <h2 className="mt-1.5 text-lg font-bold tracking-tight text-adx-primary sm:text-xl">
          Government Tenders &amp; Compliance Tracker
        </h2>
        <div className="mt-3">
          <DemoNotice compact />
        </div>
      </section>

      <FilterToolbar
        searchQuery={query}
        onSearchChange={setQuery}
        searchPlaceholder="Filter tenders by ref, authority, or title..."
        options={[
          { value: "all", label: "All", count: DEMO_TENDER_RECORDS.length },
          { value: "critical", label: "Critical" },
          { value: "in-progress", label: "Active" },
          { value: "approved", label: "Awarded" },
        ]}
        activeFilter={statusFilter}
        onFilterChange={setStatusFilter}
        totalCount={DEMO_TENDER_RECORDS.length}
        filteredCount={filtered.length}
        onReset={() => {
          setQuery("");
          setStatusFilter("all");
        }}
      />

      <div className="border-b border-adx-border bg-adx-card">
        <DataTable
          rows={filtered}
          columns={columns}
          getRowId={(r) => r.id}
          caption="Government tenders compliance register"
          selectedRowId={inspectorRecord?.id ?? null}
          onRowClick={(r) => openInspector(toTenderInspector(r))}
          viewState={viewState}
          onRecoverError={() => setViewState("demo")}
          onResetFilters={() => {
            setQuery("");
            setStatusFilter("all");
          }}
          renderExpandedRow={(row) => (
            <ul className="space-y-1">
              {row.checklistSummary.map((item) => (
                <li key={item} className="text-xs text-adx-primary">
                  · {item}
                </li>
              ))}
            </ul>
          )}
        />
      </div>
    </div>
  );
}
