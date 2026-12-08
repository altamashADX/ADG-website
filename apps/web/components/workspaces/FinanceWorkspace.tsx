"use client";

import { useEffect, useMemo, useState } from "react";
import { Lock } from "lucide-react";
import {
  DEMO_AGING_BUCKETS,
  DEMO_INVOICES,
  type DemoInvoiceRecord,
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

function toInvoiceInspector(inv: DemoInvoiceRecord): InspectorRecord {
  return {
    id: inv.id,
    code: inv.code,
    title: `${inv.account} · Invoice Slot`,
    subtitle: `Project Ref: ${inv.projectRef} · Aging: ${inv.agingBucket}`,
    moduleId: "finance",
    status: inv.status,
    isDemo: true,
    targetHref: "/projects",
    targetLabel: `Inspect ${inv.projectRef}`,
    sections: [
      {
        heading: "Ledger Record (Demo)",
        fields: [
          { label: "Invoice #", value: inv.code, mono: true },
          { label: "Account", value: inv.account },
          { label: "Project Ref", value: inv.projectRef, mono: true },
          { label: "Issue Date", value: inv.issueDate, mono: true },
          { label: "Due Date", value: inv.dueDate, mono: true },
          { label: "Aging Bucket", value: inv.agingBucket, mono: true },
          { label: "Billed Slot", value: inv.amountDisplay, mono: true },
          { label: "Balance Slot", value: inv.balanceDisplay, mono: true },
        ],
      },
    ],
    notes: inv.scheduleBreakdown.map(
      (s) => `${s.milestone}: ${s.allocation} (${s.due})`,
    ),
    futureActions: [
      { id: "record-payment", label: "Record Settlement" },
      { id: "dispatch-statement", label: "Send Statement" },
    ],
  };
}

export function FinanceWorkspace() {
  const mod = getModuleById("finance");
  const {
    viewState,
    setViewState,
    openInspector,
    inspectorRecord,
    inspectParam,
  } = useWorkspace();

  const [agingFilter, setAgingFilter] = useState<string>("all");
  const [query, setQuery] = useState("");

  useEffect(() => {
    if (!inspectParam) return;
    const match = DEMO_INVOICES.find((inv) => inv.code === inspectParam);
    if (match) {
      openInspector(toInvoiceInspector(match));
    }
  }, [inspectParam, openInspector]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return DEMO_INVOICES.filter((inv) => {
      if (agingFilter !== "all" && inv.agingBucket !== agingFilter) return false;
      if (!q) return true;
      return (
        inv.code.toLowerCase().includes(q) ||
        inv.account.toLowerCase().includes(q) ||
        inv.projectRef.toLowerCase().includes(q)
      );
    });
  }, [agingFilter, query]);

  const columns: readonly DataTableColumn<DemoInvoiceRecord>[] = useMemo(
    () => [
      {
        key: "code",
        header: "Invoice #",
        sortable: true,
        sortValue: (r) => r.code,
        render: (r) => (
          <span className="font-mono text-xs font-semibold text-adx-gold">
            {r.code}
          </span>
        ),
      },
      {
        key: "account",
        header: "Account & Job Ref",
        sortable: true,
        sortValue: (r) => r.account,
        render: (r) => (
          <div>
            <p className="font-medium text-adx-primary">{r.account}</p>
            <p className="font-mono text-[10px] text-adx-secondary">
              {r.projectRef}
            </p>
          </div>
        ),
      },
      {
        key: "dates",
        header: "Issue / Due",
        render: (r) => (
          <div className="font-mono text-[11px] text-adx-secondary">
            <p>{r.issueDate}</p>
            <p>{r.dueDate}</p>
          </div>
        ),
      },
      {
        key: "aging",
        header: "Aging",
        sortable: true,
        sortValue: (r) => r.agingBucket,
        render: (r) => (
          <span className="font-mono text-[11px] text-adx-primary">
            {r.agingBucket}
          </span>
        ),
      },
      {
        key: "amount",
        header: "Billed",
        align: "right",
        render: (r) => (
          <span className="font-mono text-xs text-adx-secondary">
            {r.amountDisplay}
          </span>
        ),
      },
      {
        key: "balance",
        header: "Balance",
        align: "right",
        render: (r) => (
          <span className="font-mono text-xs font-semibold text-adx-primary">
            {r.balanceDisplay}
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

  const bucketKeyMap: Record<string, DemoInvoiceRecord["agingBucket"]> = {
    "ag-cur": "Current",
    "ag-30": "1-30d",
    "ag-60": "31-60d",
    "ag-90": "60+d",
  };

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
              <ModuleBadge moduleId="finance" />
              <span className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
                Receivables Aging &amp; Financial Ledger Workbench
              </span>
            </div>
            <h2 className="mt-1 text-lg font-bold tracking-tight text-adx-primary sm:text-xl">
              Cash, Invoices &amp; Receivables Aging
            </h2>
          </div>

          <button
            type="button"
            disabled
            title="Available once Finance ledger is connected"
            className="inline-flex h-8 cursor-not-allowed items-center gap-1.5 rounded-[3px] border border-adx-border bg-adx-muted px-3 font-mono text-[10px] uppercase tracking-wider text-adx-secondary opacity-70"
          >
            <Lock className="h-3 w-3" aria-hidden="true" />
            <span>Issue Invoice (Future)</span>
          </button>
        </div>

        <div className="mt-3">
          <DemoNotice
            compact
            message="Demonstration receivables ledger. No real financial figures are shown; select an aging bucket to filter or expand rows for billing milestones."
          />
        </div>
      </section>

      {/* Interactive Aging Bucket Selector Strip */}
      <section
        aria-label="Receivables aging breakdown"
        className="grid grid-cols-2 gap-px border-b border-adx-border bg-adx-border sm:grid-cols-5"
      >
        <button
          type="button"
          onClick={() => setAgingFilter("all")}
          aria-pressed={agingFilter === "all"}
          className={`flex flex-col justify-between px-4 py-3 text-left transition-colors ${
            agingFilter === "all"
              ? "bg-adx-muted shadow-[inset_0_-2px_0_0_var(--adx-gold)]"
              : "bg-adx-card hover:bg-adx-muted/50"
          }`}
        >
          <span className="font-mono text-[9px] uppercase tracking-widest text-adx-secondary">
            All Receivables
          </span>
          <span className="mt-1 font-mono text-base font-bold tabular-nums text-adx-primary">
            {String(DEMO_INVOICES.length).padStart(2, "0")} Slots
          </span>
        </button>

        {DEMO_AGING_BUCKETS.map((bucket) => {
          const targetBucket = bucketKeyMap[bucket.id];
          const active = agingFilter === targetBucket;
          return (
            <button
              key={bucket.id}
              type="button"
              onClick={() =>
                setAgingFilter(active ? "all" : targetBucket)
              }
              aria-pressed={active}
              className={`flex flex-col justify-between px-4 py-3 text-left transition-colors ${
                active
                  ? "bg-adx-muted shadow-[inset_0_-2px_0_0_var(--adx-gold)]"
                  : "bg-adx-card hover:bg-adx-muted/50"
              }`}
            >
              <div className="flex w-full items-center justify-between gap-2">
                <span className="font-mono text-[9px] uppercase tracking-widest text-adx-secondary">
                  {bucket.bucket}
                </span>
                <span className="font-mono text-[10px] tabular-nums text-adx-secondary">
                  {bucket.sharePct}%
                </span>
              </div>
              <p className="mt-1 font-mono text-sm font-bold text-adx-primary">
                {bucket.amountLabel}
              </p>
              <div className="mt-2 w-full">
                <ProgressIndicator
                  value={bucket.sharePct}
                  status={bucket.status}
                />
              </div>
            </button>
          );
        })}
      </section>

      <FilterToolbar
        searchQuery={query}
        onSearchChange={setQuery}
        searchPlaceholder="Filter ledger by invoice #, account, or project..."
        totalCount={DEMO_INVOICES.length}
        filteredCount={filtered.length}
        onReset={() => {
          setQuery("");
          setAgingFilter("all");
        }}
      />

      <div className="border-b border-adx-border bg-adx-card">
        <DataTable
          rows={filtered}
          columns={columns}
          getRowId={(r) => r.id}
          caption="Finance receivables demonstration ledger"
          selectedRowId={inspectorRecord?.id ?? null}
          onRowClick={(r) => openInspector(toInvoiceInspector(r))}
          viewState={viewState}
          onRecoverError={() => setViewState("demo")}
          onResetFilters={() => {
            setQuery("");
            setAgingFilter("all");
          }}
          maxHeightClassName="max-h-[540px]"
          renderExpandedRow={(row) => (
            <div>
              <p className="mb-2 font-mono text-[10px] font-semibold uppercase tracking-wider text-adx-secondary">
                Milestone Billing Schedule (Demo)
              </p>
              <div className="grid grid-cols-1 gap-px overflow-hidden border border-adx-border bg-adx-border sm:grid-cols-2">
                {row.scheduleBreakdown.map((item) => (
                  <div
                    key={item.milestone}
                    className="flex items-center justify-between gap-3 bg-adx-card px-3 py-2 text-xs"
                  >
                    <span className="font-medium text-adx-primary">
                      {item.milestone}
                    </span>
                    <span className="font-mono text-[11px] tabular-nums text-adx-secondary">
                      {item.allocation} · {item.due}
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
