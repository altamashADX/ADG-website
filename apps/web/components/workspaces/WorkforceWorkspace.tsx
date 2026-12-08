"use client";

import { useMemo, useState } from "react";
import {
  DEMO_WORKFORCE_RECORDS,
  type DemoWorkforceRecord,
} from "@/lib/demo-data";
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

function toWorkforceInspector(unit: DemoWorkforceRecord): InspectorRecord {
  return {
    id: unit.id,
    code: unit.code,
    title: unit.unitName,
    subtitle: `${unit.lead} · ${unit.activeShift}`,
    moduleId: "workforce",
    status: unit.status,
    isDemo: true,
    sections: [
      {
        heading: "Unit Allocation (Demo)",
        fields: [
          { label: "Unit Code", value: unit.code, mono: true },
          { label: "Supervisor", value: unit.lead },
          { label: "Shift Window", value: unit.activeShift, mono: true },
          { label: "Capacity Util.", value: `${unit.allocationPct}%`, mono: true },
          { label: "Headcount Slot", value: unit.headcountDisplay, mono: true },
        ],
      },
    ],
    futureActions: [
      { id: "adjust-shift", label: "Assign Shift Roster" },
      { id: "attendance", label: "View Attendance Log" },
    ],
  };
}

export function WorkforceWorkspace() {
  const mod = getModuleById("workforce");
  const { viewState, setViewState, openInspector, inspectorRecord } =
    useWorkspace();
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return DEMO_WORKFORCE_RECORDS;
    return DEMO_WORKFORCE_RECORDS.filter(
      (u) =>
        u.code.toLowerCase().includes(q) ||
        u.unitName.toLowerCase().includes(q) ||
        u.lead.toLowerCase().includes(q),
    );
  }, [query]);

  const columns: readonly DataTableColumn<DemoWorkforceRecord>[] = useMemo(
    () => [
      {
        key: "code",
        header: "Unit",
        sortable: true,
        sortValue: (r) => r.code,
        render: (r) => (
          <span className="font-mono text-xs font-semibold text-adx-gold">
            {r.code}
          </span>
        ),
      },
      {
        key: "name",
        header: "Department & Lead",
        sortable: true,
        sortValue: (r) => r.unitName,
        render: (r) => (
          <div>
            <p className="font-medium text-adx-primary">{r.unitName}</p>
            <p className="text-[11px] text-adx-secondary">{r.lead}</p>
          </div>
        ),
      },
      {
        key: "shift",
        header: "Active Shift",
        render: (r) => (
          <span className="font-mono text-[11px] text-adx-secondary">
            {r.activeShift}
          </span>
        ),
      },
      {
        key: "allocation",
        header: "Allocation",
        sortable: true,
        sortValue: (r) => r.allocationPct,
        render: (r) => (
          <div className="w-32">
            <ProgressIndicator
              value={r.allocationPct}
              moduleId="workforce"
              showValue
            />
          </div>
        ),
      },
      {
        key: "headcount",
        header: "Roster Slot",
        align: "right",
        render: (r) => (
          <span className="font-mono text-xs text-adx-primary">
            {r.headcountDisplay}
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
        <ModuleBadge moduleId="workforce" />
        <h2 className="mt-1.5 text-lg font-bold tracking-tight text-adx-primary sm:text-xl">
          Workforce Capacity &amp; Shift Allocation
        </h2>
        <div className="mt-3">
          <DemoNotice compact />
        </div>
      </section>

      <FilterToolbar
        searchQuery={query}
        onSearchChange={setQuery}
        searchPlaceholder="Filter units or supervisors..."
        totalCount={DEMO_WORKFORCE_RECORDS.length}
        filteredCount={filtered.length}
        onReset={() => setQuery("")}
      />

      <div className="border-b border-adx-border bg-adx-card">
        <DataTable
          rows={filtered}
          columns={columns}
          getRowId={(r) => r.id}
          caption="Workforce units and capacity demonstration table"
          selectedRowId={inspectorRecord?.id ?? null}
          onRowClick={(r) => openInspector(toWorkforceInspector(r))}
          viewState={viewState}
          onRecoverError={() => setViewState("demo")}
          onResetFilters={() => setQuery("")}
        />
      </div>
    </div>
  );
}
