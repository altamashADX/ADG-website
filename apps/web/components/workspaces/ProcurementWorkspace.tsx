"use client";

import { useEffect, useMemo, useState } from "react";
import { Lock } from "lucide-react";
import {
  DEMO_PROCUREMENT_RECORDS,
  type DemoProcurementRecord,
} from "@/lib/demo-data";
import { getModuleById } from "@/lib/modules";
import {
  useWorkspace,
  type InspectorRecord,
} from "@/components/shell/WorkspaceContext";
import { DataTable, type DataTableColumn } from "@/components/ui/DataTable";
import { FilterToolbar } from "@/components/ui/FilterToolbar";
import { ModuleBadge } from "@/components/ui/ModuleBadge";
import { DemoNotice } from "@/components/ui/StateView";
import { StatusBadge } from "@/components/ui/StatusBadge";

function toProcurementInspector(po: DemoProcurementRecord): InspectorRecord {
  return {
    id: po.id,
    code: po.code,
    title: po.category,
    subtitle: `${po.vendor} · Project ${po.projectRef}`,
    moduleId: "procurement",
    status: po.status,
    isDemo: true,
    targetHref: "/projects",
    targetLabel: `Inspect ${po.projectRef}`,
    sections: [
      {
        heading: "Requisition & PO Details (Demo)",
        fields: [
          { label: "PO Code", value: po.code, mono: true },
          { label: "Vendor", value: po.vendor },
          { label: "Material Spec", value: po.category },
          { label: "Linked Job", value: po.projectRef, mono: true },
          { label: "Lead Time", value: po.leadTime, mono: true },
          { label: "Amount Slot", value: po.amountDisplay, mono: true },
        ],
      },
    ],
    futureActions: [
      { id: "release-po", label: "Release Purchase Order" },
      { id: "log-grn", label: "Log Goods Receipt" },
    ],
  };
}

export function ProcurementWorkspace() {
  const mod = getModuleById("procurement");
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
    const match = DEMO_PROCUREMENT_RECORDS.find((p) => p.code === inspectParam);
    if (match) openInspector(toProcurementInspector(match));
  }, [inspectParam, openInspector]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return DEMO_PROCUREMENT_RECORDS.filter((po) => {
      if (statusFilter !== "all" && po.status !== statusFilter) return false;
      if (!q) return true;
      return (
        po.code.toLowerCase().includes(q) ||
        po.vendor.toLowerCase().includes(q) ||
        po.category.toLowerCase().includes(q)
      );
    });
  }, [query, statusFilter]);

  const columns: readonly DataTableColumn<DemoProcurementRecord>[] = useMemo(
    () => [
      {
        key: "code",
        header: "PO #",
        sortable: true,
        sortValue: (r) => r.code,
        render: (r) => (
          <span className="font-mono text-xs font-semibold text-adx-gold">
            {r.code}
          </span>
        ),
      },
      {
        key: "material",
        header: "Material & Vendor",
        sortable: true,
        sortValue: (r) => r.category,
        render: (r) => (
          <div>
            <p className="font-medium text-adx-primary">{r.category}</p>
            <p className="text-[11px] text-adx-secondary">{r.vendor}</p>
          </div>
        ),
      },
      {
        key: "projectRef",
        header: "Linked Job",
        render: (r) => (
          <span className="font-mono text-xs text-adx-primary">
            {r.projectRef}
          </span>
        ),
      },
      {
        key: "leadTime",
        header: "Lead Time",
        render: (r) => (
          <span className="font-mono text-xs text-adx-secondary">
            {r.leadTime}
          </span>
        ),
      },
      {
        key: "amount",
        header: "Value Slot",
        align: "right",
        render: (r) => (
          <span className="font-mono text-xs text-adx-primary">
            {r.amountDisplay}
          </span>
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
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <ModuleBadge moduleId="procurement" />
            <h2 className="mt-1.5 text-lg font-bold tracking-tight text-adx-primary sm:text-xl">
              Material Requisitions &amp; Purchase Orders
            </h2>
          </div>
          <button
            type="button"
            disabled
            className="inline-flex h-8 cursor-not-allowed items-center gap-1.5 rounded-[3px] border border-adx-border bg-adx-muted px-3 font-mono text-[10px] uppercase tracking-wider text-adx-secondary opacity-70"
          >
            <Lock className="h-3 w-3" aria-hidden="true" />
            <span>Raise Requisition (Future)</span>
          </button>
        </div>
        <div className="mt-3">
          <DemoNotice compact />
        </div>
      </section>

      <FilterToolbar
        searchQuery={query}
        onSearchChange={setQuery}
        searchPlaceholder="Filter POs, vendors, or materials..."
        options={[
          { value: "all", label: "All", count: DEMO_PROCUREMENT_RECORDS.length },
          { value: "pending", label: "Pending" },
          { value: "approved", label: "Approved" },
          { value: "success", label: "Delivered" },
        ]}
        activeFilter={statusFilter}
        onFilterChange={setStatusFilter}
        totalCount={DEMO_PROCUREMENT_RECORDS.length}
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
          caption="Procurement purchase orders demonstration register"
          selectedRowId={inspectorRecord?.id ?? null}
          onRowClick={(r) => openInspector(toProcurementInspector(r))}
          viewState={viewState}
          onRecoverError={() => setViewState("demo")}
          onResetFilters={() => {
            setQuery("");
            setStatusFilter("all");
          }}
        />
      </div>
    </div>
  );
}
