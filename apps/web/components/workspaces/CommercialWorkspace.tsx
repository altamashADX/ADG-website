"use client";

import { useEffect, useMemo, useState } from "react";
import { Lock } from "lucide-react";
import { DEMO_QUOTATIONS, type DemoQuotationRecord } from "@/lib/demo-data";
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

const PIPELINE_STAGES: readonly DemoQuotationRecord["stage"][] = [
  "Enquiry Intake",
  "Drafting",
  "Client Review",
  "Approved",
  "Rejected",
];

function toQuoteInspector(q: DemoQuotationRecord): InspectorRecord {
  return {
    id: q.id,
    code: q.code,
    title: q.scopeTitle,
    subtitle: `${q.client} · ${q.revision}`,
    moduleId: "commercial",
    status: q.status,
    isDemo: true,
    sections: [
      {
        heading: "Commercial Summary (Demo)",
        fields: [
          { label: "Quote Code", value: q.code, mono: true },
          { label: "Revision", value: q.revision, mono: true },
          { label: "Stage", value: q.stage },
          { label: "Estimated Value", value: q.amountDisplay, mono: true },
          { label: "Margin Slot", value: q.marginDisplay, mono: true },
          { label: "Validity", value: q.validityWindow, mono: true },
        ],
      },
    ],
    notes: q.lineItems.map((li) => `${li.item} — ${li.spec} (${li.qty})`),
    futureActions: [
      { id: "issue", label: "Issue Revision PDF" },
      { id: "approve", label: "Commercial Sign-Off" },
    ],
  };
}

export function CommercialWorkspace() {
  const mod = getModuleById("commercial");
  const {
    viewState,
    setViewState,
    openInspector,
    inspectorRecord,
    inspectParam,
  } = useWorkspace();

  const [stageFilter, setStageFilter] = useState<string>("all");
  const [query, setQuery] = useState("");

  useEffect(() => {
    if (!inspectParam) return;
    const match = DEMO_QUOTATIONS.find((q) => q.code === inspectParam);
    if (match) {
      openInspector(toQuoteInspector(match));
    }
  }, [inspectParam, openInspector]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return DEMO_QUOTATIONS.filter((item) => {
      if (stageFilter !== "all" && item.stage !== stageFilter) return false;
      if (!q) return true;
      return (
        item.code.toLowerCase().includes(q) ||
        item.client.toLowerCase().includes(q) ||
        item.scopeTitle.toLowerCase().includes(q)
      );
    });
  }, [query, stageFilter]);

  const columns: readonly DataTableColumn<DemoQuotationRecord>[] = useMemo(
    () => [
      {
        key: "code",
        header: "Quote ID",
        sortable: true,
        sortValue: (r) => r.code,
        render: (r) => (
          <div>
            <span className="font-mono text-xs font-semibold text-adx-gold">
              {r.code}
            </span>
            <span className="ml-1.5 font-mono text-[10px] text-adx-secondary">
              {r.revision}
            </span>
          </div>
        ),
      },
      {
        key: "scope",
        header: "Scope & Client",
        sortable: true,
        sortValue: (r) => r.scopeTitle,
        render: (r) => (
          <div>
            <p className="font-medium text-adx-primary">{r.scopeTitle}</p>
            <p className="text-[11px] text-adx-secondary">{r.client}</p>
          </div>
        ),
      },
      {
        key: "stage",
        header: "Pipeline Stage",
        sortable: true,
        sortValue: (r) => r.stage,
        render: (r) => (
          <span className="font-mono text-[11px] text-adx-primary">
            {r.stage}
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
        key: "margin",
        header: "Margin",
        align: "right",
        render: (r) => (
          <span className="font-mono text-xs text-adx-secondary">
            {r.marginDisplay}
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
            <div className="flex items-center gap-2">
              <ModuleBadge moduleId="commercial" />
              <span className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
                Stage-Gated Quotation &amp; BOQ Workbench
              </span>
            </div>
            <h2 className="mt-1 text-lg font-bold tracking-tight text-adx-primary sm:text-xl">
              Commercial Pipeline &amp; Quotations
            </h2>
          </div>
          <button
            type="button"
            disabled
            title="Available once Commercial engine is connected"
            className="inline-flex h-8 cursor-not-allowed items-center gap-1.5 rounded-[3px] border border-adx-border bg-adx-muted px-3 font-mono text-[10px] uppercase tracking-wider text-adx-secondary opacity-70"
          >
            <Lock className="h-3 w-3" aria-hidden="true" />
            <span>Draft Quotation (Future)</span>
          </button>
        </div>
        <div className="mt-3">
          <DemoNotice
            compact
            message="Demonstration quotations and stage pipeline. Click a pipeline stage to filter or expand any row to inspect BOQ scope lines."
          />
        </div>
      </section>

      {/* Interactive Stage Gate Funnel Strip */}
      <section
        aria-label="Commercial pipeline stages"
        className="grid grid-cols-2 gap-px border-b border-adx-border bg-adx-border sm:grid-cols-3 lg:grid-cols-6"
      >
        <button
          type="button"
          onClick={() => setStageFilter("all")}
          aria-pressed={stageFilter === "all"}
          className={`flex flex-col items-start justify-between px-4 py-3 text-left transition-colors ${
            stageFilter === "all"
              ? "bg-adx-muted shadow-[inset_0_-2px_0_0_var(--adx-gold)]"
              : "bg-adx-card hover:bg-adx-muted/50"
          }`}
        >
          <span className="font-mono text-[9px] uppercase tracking-widest text-adx-secondary">
            All Stages
          </span>
          <span className="mt-1 font-mono text-lg font-bold tabular-nums text-adx-primary">
            {String(DEMO_QUOTATIONS.length).padStart(2, "0")}
          </span>
        </button>

        {PIPELINE_STAGES.map((stage) => {
          const count = DEMO_QUOTATIONS.filter((q) => q.stage === stage).length;
          const active = stageFilter === stage;
          return (
            <button
              key={stage}
              type="button"
              onClick={() => setStageFilter(active ? "all" : stage)}
              aria-pressed={active}
              className={`flex flex-col items-start justify-between px-4 py-3 text-left transition-colors ${
                active
                  ? "bg-adx-muted shadow-[inset_0_-2px_0_0_var(--adx-gold)]"
                  : "bg-adx-card hover:bg-adx-muted/50"
              }`}
            >
              <span className="font-mono text-[9px] uppercase tracking-widest text-adx-secondary">
                {stage}
              </span>
              <span className="mt-1 font-mono text-lg font-bold tabular-nums text-adx-primary">
                {String(count).padStart(2, "0")}
              </span>
            </button>
          );
        })}
      </section>

      <FilterToolbar
        searchQuery={query}
        onSearchChange={setQuery}
        searchPlaceholder="Filter quotations by ID, client, or scope..."
        totalCount={DEMO_QUOTATIONS.length}
        filteredCount={filtered.length}
        onReset={() => {
          setQuery("");
          setStageFilter("all");
        }}
      />

      <div className="border-b border-adx-border bg-adx-card">
        <DataTable
          rows={filtered}
          columns={columns}
          getRowId={(r) => r.id}
          caption="Commercial quotations demonstration register"
          selectedRowId={inspectorRecord?.id ?? null}
          onRowClick={(r) => openInspector(toQuoteInspector(r))}
          viewState={viewState}
          onRecoverError={() => setViewState("demo")}
          onResetFilters={() => {
            setQuery("");
            setStageFilter("all");
          }}
          maxHeightClassName="max-h-[540px]"
          renderExpandedRow={(row) => (
            <div>
              <p className="mb-2 font-mono text-[10px] font-semibold uppercase tracking-wider text-adx-secondary">
                Sample BOQ Line Structure (Demo) · Validity: {row.validityWindow}
              </p>
              <div className="grid grid-cols-1 gap-px overflow-hidden border border-adx-border bg-adx-border sm:grid-cols-2">
                {row.lineItems.map((line) => (
                  <div
                    key={line.item}
                    className="flex items-center justify-between gap-3 bg-adx-card px-3 py-2 text-xs"
                  >
                    <div>
                      <p className="font-medium text-adx-primary">{line.item}</p>
                      <p className="text-[11px] text-adx-secondary">{line.spec}</p>
                    </div>
                    <span className="font-mono text-[11px] text-adx-secondary">
                      {line.qty}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        />
      </div>
    </div>
  );
}
