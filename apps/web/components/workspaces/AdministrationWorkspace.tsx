"use client";

import { CmsManagerPanel } from "./CmsManagerPanel";
import { MODULE_REGISTRY, type ModuleDefinition } from "@/lib/modules";
import { BRAND_TOKENS } from "@/lib/theme";
import { useWorkspace } from "@/components/shell/WorkspaceContext";
import { DataTable, type DataTableColumn } from "@/components/ui/DataTable";
import { ModuleBadge } from "@/components/ui/ModuleBadge";
import { StatusBadge } from "@/components/ui/StatusBadge";

const MODULE_COLUMNS: readonly DataTableColumn<ModuleDefinition>[] = [
  {
    key: "group",
    header: "Group",
    sortable: true,
    sortValue: (m) => m.group,
    render: (m) => (
      <span className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
        {m.group}
      </span>
    ),
  },
  {
    key: "module",
    header: "Module",
    sortable: true,
    sortValue: (m) => m.name,
    render: (m) => <ModuleBadge moduleId={m.id} />,
  },
  {
    key: "route",
    header: "Route",
    render: (m) => (
      <span className="font-mono text-xs text-adx-primary">{m.route}</span>
    ),
  },
  {
    key: "color",
    header: "Token",
    render: (m) => (
      <span className="font-mono text-xs text-adx-secondary">{m.color}</span>
    ),
  },
  {
    key: "shellState",
    header: "Shell Status",
    align: "right",
    render: (m) => (
      <StatusBadge
        status={m.id === "command-centre" || m.id === "settings" ? "approved" : "draft"}
        label={
          m.id === "command-centre" || m.id === "settings"
            ? "Active UI"
            : "Frontend Shell"
        }
      />
    ),
  },
];

export function AdministrationWorkspace() {
  const { viewState, setViewState } = useWorkspace();

  return (
    <div className="w-full">
      <section className="relative border-b border-adx-border bg-adx-card px-4 py-4 sm:px-6">
        <div
          className="absolute inset-y-0 left-0 w-[3px] bg-[#64748B]"
          aria-hidden="true"
        />
        <ModuleBadge moduleId="administration" />
        <h2 className="mt-1.5 text-lg font-bold tracking-tight text-adx-primary sm:text-xl">
          System Governance &amp; Module Registry
        </h2>
        <p className="mt-1 text-xs text-adx-secondary">
          Organisation scope: {BRAND_TOKENS.organisation} · Ecosystem:{" "}
          {BRAND_TOKENS.fullBrand}. Role-based access control and live audit
          policies activate upon backend auth integration.
        </p>
      </section>

      <div className="grid grid-cols-1 gap-px border-b border-adx-border bg-adx-border sm:grid-cols-3">
        <div className="bg-adx-muted/60 px-5 py-3.5">
          <p className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
            Operating Entity
          </p>
          <p className="mt-1 text-sm font-semibold text-adx-primary">
            {BRAND_TOKENS.organisation}
          </p>
        </div>
        <div className="bg-adx-muted/60 px-5 py-3.5">
          <p className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
            Registered Modules
          </p>
          <p className="mt-1 font-mono text-sm font-semibold tabular-nums text-adx-primary">
            {String(MODULE_REGISTRY.length).padStart(2, "0")} Active Routes
          </p>
        </div>
        <div className="bg-adx-muted/60 px-5 py-3.5">
          <p className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
            Authentication Boundary
          </p>
          <p className="mt-1 font-mono text-xs font-medium text-adx-gold">
            (workspace) Group Isolated
          </p>
        </div>
      </div>

      <CmsManagerPanel />
      <div className="border-b border-adx-border bg-adx-card">
        <DataTable
          rows={MODULE_REGISTRY}
          columns={MODULE_COLUMNS}
          getRowId={(m) => m.id}
          caption="Registered ADX OS system modules"
          viewState={viewState === "loading" || viewState === "error" ? viewState : "demo"}
          onRecoverError={() => setViewState("demo")}
          maxHeightClassName="max-h-[540px]"
        />
      </div>
    </div>
  );
}
