"use client";

import { useMemo, useState } from "react";
import { Lock } from "lucide-react";
import {
  DEMO_AUTOMATION_RECORDS,
  type DemoAutomationRecord,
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

function toAutomationInspector(rule: DemoAutomationRecord): InspectorRecord {
  return {
    id: rule.id,
    code: rule.code,
    title: rule.triggerName,
    subtitle: `${rule.cadence} · ${rule.lastRunLabel}`,
    moduleId: "ai-automations",
    status: rule.status,
    isDemo: true,
    sections: [
      {
        heading: "Automation Blueprint (Demo)",
        fields: [
          { label: "Rule ID", value: rule.code, mono: true },
          { label: "Trigger Cadence", value: rule.cadence },
          { label: "Execution State", value: rule.lastRunLabel, mono: true },
        ],
      },
    ],
    notes: [rule.ruleSummary],
    futureActions: [
      { id: "enable-rule", label: "Enable Rule Trigger" },
      { id: "test-run", label: "Dry Run Pipeline" },
    ],
  };
}

export function AiAutomationsWorkspace() {
  const mod = getModuleById("ai-automations");
  const { viewState, setViewState, openInspector, inspectorRecord } =
    useWorkspace();
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return DEMO_AUTOMATION_RECORDS;
    return DEMO_AUTOMATION_RECORDS.filter(
      (r) =>
        r.code.toLowerCase().includes(q) ||
        r.triggerName.toLowerCase().includes(q) ||
        r.ruleSummary.toLowerCase().includes(q),
    );
  }, [query]);

  const columns: readonly DataTableColumn<DemoAutomationRecord>[] = useMemo(
    () => [
      {
        key: "code",
        header: "Rule ID",
        sortable: true,
        sortValue: (r) => r.code,
        render: (r) => (
          <span className="font-mono text-xs font-semibold text-adx-gold">
            {r.code}
          </span>
        ),
      },
      {
        key: "trigger",
        header: "Workflow Trigger",
        render: (r) => (
          <div>
            <p className="font-medium text-adx-primary">{r.triggerName}</p>
            <p className="text-[11px] text-adx-secondary">{r.ruleSummary}</p>
          </div>
        ),
      },
      {
        key: "source",
        header: "Target Module",
        render: (r) => <ModuleBadge moduleId={r.sourceModule} minimal />,
      },
      {
        key: "cadence",
        header: "Schedule",
        render: (r) => (
          <span className="font-mono text-[11px] text-adx-secondary">
            {r.cadence}
          </span>
        ),
      },
      {
        key: "status",
        header: "Status",
        align: "right",
        render: (r) => <StatusBadge status={r.status} label="Pending Engine" />,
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
            <ModuleBadge moduleId="ai-automations" />
            <h2 className="mt-1.5 text-lg font-bold tracking-tight text-adx-primary sm:text-xl">
              AI &amp; Operational Automation Console
            </h2>
          </div>
          <button
            type="button"
            disabled
            className="inline-flex h-8 cursor-not-allowed items-center gap-1.5 rounded-[3px] border border-adx-border bg-adx-muted px-3 font-mono text-[10px] uppercase tracking-wider text-adx-secondary opacity-70"
          >
            <Lock className="h-3 w-3" aria-hidden="true" />
            <span>New Rule (Future)</span>
          </button>
        </div>
        <div className="mt-3">
          <DemoNotice
            compact
            message="Demonstration automation blueprints. Execution workers are not connected in this frontend phase."
          />
        </div>
      </section>

      <FilterToolbar
        searchQuery={query}
        onSearchChange={setQuery}
        searchPlaceholder="Filter automation rules..."
        totalCount={DEMO_AUTOMATION_RECORDS.length}
        filteredCount={filtered.length}
        onReset={() => setQuery("")}
      />

      <div className="border-b border-adx-border bg-adx-card">
        <DataTable
          rows={filtered}
          columns={columns}
          getRowId={(r) => r.id}
          caption="AI and automations demonstration rule register"
          selectedRowId={inspectorRecord?.id ?? null}
          onRowClick={(r) => openInspector(toAutomationInspector(r))}
          viewState={viewState}
          onRecoverError={() => setViewState("demo")}
          onResetFilters={() => setQuery("")}
        />
      </div>
    </div>
  );
}
