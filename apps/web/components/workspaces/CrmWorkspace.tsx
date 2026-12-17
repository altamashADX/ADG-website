"use client";

import { useMemo, useState } from "react";
import { ArrowUpRight, Lock } from "lucide-react";
import { LiveEnquiriesPanel } from "./LiveEnquiriesPanel";
import { DEMO_CRM_RECORDS, type DemoCrmRecord } from "@/lib/demo-data";
import { getModuleById } from "@/lib/modules";
import {
  useWorkspace,
  type InspectorRecord,
} from "@/components/shell/WorkspaceContext";
import { DataTable, type DataTableColumn } from "@/components/ui/DataTable";
import { FilterToolbar, type FilterOption } from "@/components/ui/FilterToolbar";
import { ModuleBadge } from "@/components/ui/ModuleBadge";
import { DemoNotice, StateView } from "@/components/ui/StateView";
import { StatusBadge } from "@/components/ui/StatusBadge";

function toCrmInspector(record: DemoCrmRecord): InspectorRecord {
  return {
    id: record.id,
    code: record.code,
    title: record.accountName,
    subtitle: `${record.recordType} · ${record.sector}`,
    moduleId: "crm",
    status: record.status,
    isDemo: true,
    sections: [
      {
        heading: "Account & Contact (Demo)",
        fields: [
          { label: "Reference", value: record.code, mono: true },
          { label: "Contact", value: record.contactName },
          { label: "Role", value: record.contactRole },
          { label: "Channel", value: record.channel },
          { label: "Last Activity", value: record.lastTouch, mono: true },
        ],
      },
    ],
    notes: [record.briefSummary],
    futureActions: [
      { id: "log-note", label: "Log Interaction" },
      { id: "convert-quote", label: "Create Quotation" },
    ],
  };
}

export function CrmWorkspace() {
  const mod = getModuleById("crm");
  const { viewState, setViewState, openInspector, inspectParam } =
    useWorkspace();

  const [query, setQuery] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const filterOptions: readonly FilterOption[] = useMemo(
    () => [
      { value: "all", label: "All", count: DEMO_CRM_RECORDS.length },
      {
        value: "Enquiry",
        label: "Enquiries",
        count: DEMO_CRM_RECORDS.filter((r) => r.recordType === "Enquiry").length,
      },
      {
        value: "Account",
        label: "Accounts",
        count: DEMO_CRM_RECORDS.filter((r) => r.recordType === "Account").length,
      },
    ],
    [],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return DEMO_CRM_RECORDS.filter((rec) => {
      if (typeFilter !== "all" && rec.recordType !== typeFilter) return false;
      if (!q) return true;
      return (
        rec.code.toLowerCase().includes(q) ||
        rec.accountName.toLowerCase().includes(q) ||
        rec.sector.toLowerCase().includes(q) ||
        rec.contactName.toLowerCase().includes(q)
      );
    });
  }, [query, typeFilter]);

  const activeRecord = useMemo(() => {
    if (selectedId) {
      const found = filtered.find((r) => r.id === selectedId);
      if (found) return found;
    }
    if (inspectParam) {
      const deepLinked = DEMO_CRM_RECORDS.find((r) => r.code === inspectParam);
      if (deepLinked) return deepLinked;
    }
    return filtered[0] ?? null;
  }, [filtered, inspectParam, selectedId]);

  const columns: readonly DataTableColumn<DemoCrmRecord>[] = useMemo(
    () => [
      {
        key: "code",
        header: "Ref",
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
        header: "Account & Contact",
        sortable: true,
        sortValue: (r) => r.accountName,
        render: (r) => (
          <div>
            <p className="font-medium text-adx-primary">{r.accountName}</p>
            <p className="text-[11px] text-adx-secondary">
              {r.contactName} · {r.sector}
            </p>
          </div>
        ),
      },
      {
        key: "type",
        header: "Class",
        sortable: true,
        sortValue: (r) => r.recordType,
        render: (r) => (
          <span className="font-mono text-[11px] uppercase tracking-wider text-adx-secondary">
            {r.recordType}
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
      <LiveEnquiriesPanel />

      {/* Module Strip */}
      <section className="relative border-b border-adx-border bg-adx-card px-4 py-4 sm:px-6">
        <div
          style={{ backgroundColor: mod.color }}
          className="absolute inset-y-0 left-0 w-[3px]"
          aria-hidden="true"
        />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <ModuleBadge moduleId="crm" />
              <span className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
                Master-Detail Account &amp; Enquiry Console
              </span>
            </div>
            <h2 className="mt-1 text-lg font-bold tracking-tight text-adx-primary sm:text-xl">
              Client Accounts &amp; Inbound Enquiries
            </h2>
          </div>
          <button
            type="button"
            disabled
            title="Available once CRM backend is connected"
            className="inline-flex h-8 cursor-not-allowed items-center gap-1.5 rounded-[3px] border border-adx-border bg-adx-muted px-3 font-mono text-[10px] uppercase tracking-wider text-adx-secondary opacity-70"
          >
            <Lock className="h-3 w-3" aria-hidden="true" />
            <span>New Enquiry (Future)</span>
          </button>
        </div>
        <div className="mt-3">
          <DemoNotice
            compact
            message="Demonstration client accounts and enquiry queue. Select any row to inspect the account dossier."
          />
        </div>
      </section>

      <FilterToolbar
        searchQuery={query}
        onSearchChange={setQuery}
        searchPlaceholder="Search client, code, or sector..."
        filterLabel="Filter CRM records"
        options={filterOptions}
        activeFilter={typeFilter}
        onFilterChange={setTypeFilter}
        totalCount={DEMO_CRM_RECORDS.length}
        filteredCount={filtered.length}
        onReset={() => {
          setQuery("");
          setTypeFilter("all");
        }}
      />

      {/* Split Master-Detail Console */}
      <div className="grid grid-cols-1 gap-px border-b border-adx-border bg-adx-border lg:grid-cols-12">
        {/* Left: Register */}
        <div className="bg-adx-card lg:col-span-7">
          <DataTable
            rows={filtered}
            columns={columns}
            getRowId={(r) => r.id}
            caption="CRM accounts and enquiries demonstration register"
            selectedRowId={activeRecord?.id ?? null}
            onRowClick={(r) => {
              setSelectedId(r.id);
            }}
            viewState={viewState}
            onRecoverError={() => setViewState("demo")}
            onResetFilters={() => {
              setQuery("");
              setTypeFilter("all");
            }}
            maxHeightClassName="max-h-[560px]"
          />
        </div>

        {/* Right: Docked Account Dossier */}
        <aside
          aria-label="Selected client dossier"
          className="bg-adx-sidebar p-5 lg:col-span-5"
        >
          {viewState === "loading" ? (
            <StateView variant="loading" rows={4} />
          ) : viewState === "error" ? (
            <StateView
              variant="error"
              onRetry={() => setViewState("demo")}
            />
          ) : viewState === "empty" || !activeRecord ? (
            <StateView
              variant="empty"
              title="No Account Selected"
              description="Select a client or enquiry from the register to inspect contact details and brief history."
            />
          ) : (
            <div className="space-y-5">
              <div className="flex items-start justify-between gap-3 border-b border-adx-border pb-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-adx-gold">
                      {activeRecord.code}
                    </span>
                    <span className="rounded-[2px] border border-adx-border bg-adx-muted px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-widest text-adx-secondary">
                      DEMO
                    </span>
                    <StatusBadge status={activeRecord.status} />
                  </div>
                  <h3 className="mt-2 text-base font-bold text-adx-primary">
                    {activeRecord.accountName}
                  </h3>
                  <p className="mt-0.5 text-xs text-adx-secondary">
                    {activeRecord.recordType} · {activeRecord.sector}
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => openInspector(toCrmInspector(activeRecord))}
                  className="inline-flex h-7 shrink-0 items-center gap-1 rounded-[3px] border border-adx-gold/40 bg-adx-muted px-2.5 font-mono text-[10px] uppercase tracking-wider text-adx-gold hover:bg-adx-hover"
                >
                  <span>Drawer</span>
                  <ArrowUpRight className="h-3 w-3" aria-hidden="true" />
                </button>
              </div>

              <div>
                <p className="mb-2 font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-adx-secondary">
                  Primary Stakeholder (Demo)
                </p>
                <dl className="divide-y divide-adx-border border border-adx-border bg-adx-card">
                  <div className="flex justify-between gap-4 px-3 py-2 text-xs">
                    <dt className="text-adx-secondary">Contact</dt>
                    <dd className="font-medium text-adx-primary">
                      {activeRecord.contactName}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-4 px-3 py-2 text-xs">
                    <dt className="text-adx-secondary">Role</dt>
                    <dd className="font-medium text-adx-primary">
                      {activeRecord.contactRole}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-4 px-3 py-2 text-xs">
                    <dt className="text-adx-secondary">Intake Channel</dt>
                    <dd className="font-medium text-adx-primary">
                      {activeRecord.channel}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-4 px-3 py-2 text-xs">
                    <dt className="text-adx-secondary">Last Touch</dt>
                    <dd className="font-mono font-medium text-adx-primary">
                      {activeRecord.lastTouch}
                    </dd>
                  </div>
                </dl>
              </div>

              <div>
                <p className="mb-2 font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-adx-secondary">
                  Brief &amp; Context (Demo)
                </p>
                <p className="border-l-2 border-adx-gold/50 bg-adx-card px-3.5 py-2.5 text-xs leading-relaxed text-adx-secondary">
                  {activeRecord.briefSummary}
                </p>
              </div>

              <div className="border-t border-adx-border pt-4">
                <p className="mb-2 font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-adx-secondary">
                  Actions (Future Capability · Backend Pending)
                </p>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    disabled
                    className="inline-flex h-8 cursor-not-allowed items-center gap-1.5 rounded-[3px] border border-adx-border bg-adx-muted px-3 font-mono text-[10px] uppercase tracking-wider text-adx-secondary opacity-65"
                  >
                    <Lock className="h-3 w-3" aria-hidden="true" />
                    <span>Log Interaction</span>
                  </button>
                  <button
                    type="button"
                    disabled
                    className="inline-flex h-8 cursor-not-allowed items-center gap-1.5 rounded-[3px] border border-adx-border bg-adx-muted px-3 font-mono text-[10px] uppercase tracking-wider text-adx-secondary opacity-65"
                  >
                    <Lock className="h-3 w-3" aria-hidden="true" />
                    <span>Issue Quote Brief</span>
                  </button>
                </div>
              </div>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
