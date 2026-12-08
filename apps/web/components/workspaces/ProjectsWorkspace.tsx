"use client";

import { useEffect, useMemo, useState } from "react";
import { GanttChart, Lock, Table2 } from "lucide-react";
import { DEMO_ACTIVE_PROJECTS, type DemoProjectRecord } from "@/lib/demo-data";
import { getModuleById } from "@/lib/modules";
import {
  useWorkspace,
  type InspectorRecord,
} from "@/components/shell/WorkspaceContext";
import { DataTable, type DataTableColumn } from "@/components/ui/DataTable";
import { FilterToolbar, type FilterOption } from "@/components/ui/FilterToolbar";
import { ModuleBadge } from "@/components/ui/ModuleBadge";
import { ProgressIndicator, TimelineBar } from "@/components/ui/ProgressIndicator";
import { DemoNotice, StateView } from "@/components/ui/StateView";
import { StatusBadge } from "@/components/ui/StatusBadge";

const PROJECT_STAGES = [
  "Brief",
  "Design",
  "Fabrication",
  "QA",
  "Handover",
] as const;

type ProjectViewMode = "timeline" | "register";

function toProjectInspector(p: DemoProjectRecord): InspectorRecord {
  return {
    id: p.id,
    code: p.code,
    title: p.title,
    subtitle: `${p.client} · ${p.stage} Stage`,
    moduleId: "projects",
    status: p.status,
    isDemo: true,
    sections: [
      {
        heading: "Execution Schedule (Demo)",
        fields: [
          { label: "Job ID", value: p.code, mono: true },
          { label: "Client Account", value: p.client },
          { label: "Phase Gate", value: `${p.stage} (${p.stageIndex}/5)` },
          { label: "Progress", value: `${p.progress}%`, mono: true },
          { label: "Target Window", value: p.targetWindow, mono: true },
          { label: "Owner Unit", value: p.owner },
        ],
      },
    ],
    notes: p.deliverables,
    futureActions: [
      { id: "advance-stage", label: "Advance Stage Gate" },
      { id: "assign-crew", label: "Assign Production Crew" },
    ],
  };
}

export function ProjectsWorkspace() {
  const mod = getModuleById("projects");
  const {
    viewState,
    setViewState,
    openInspector,
    inspectorRecord,
    inspectParam,
  } = useWorkspace();

  const [mode, setMode] = useState<ProjectViewMode>("timeline");
  const [statusFilter, setStatusFilter] = useState("all");
  const [query, setQuery] = useState("");

  useEffect(() => {
    if (!inspectParam) return;
    const match = DEMO_ACTIVE_PROJECTS.find((p) => p.code === inspectParam);
    if (match) {
      openInspector(toProjectInspector(match));
    }
  }, [inspectParam, openInspector]);

  const filterOptions: readonly FilterOption[] = useMemo(
    () => [
      { value: "all", label: "All", count: DEMO_ACTIVE_PROJECTS.length },
      {
        value: "in-progress",
        label: "Active",
        count: DEMO_ACTIVE_PROJECTS.filter((p) => p.status === "in-progress").length,
      },
      {
        value: "approved",
        label: "QA Ready",
        count: DEMO_ACTIVE_PROJECTS.filter((p) => p.status === "approved").length,
      },
      {
        value: "on-hold",
        label: "On Hold",
        count: DEMO_ACTIVE_PROJECTS.filter((p) => p.status === "on-hold").length,
      },
    ],
    [],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return DEMO_ACTIVE_PROJECTS.filter((p) => {
      if (statusFilter !== "all" && p.status !== statusFilter) return false;
      if (!q) return true;
      return (
        p.code.toLowerCase().includes(q) ||
        p.title.toLowerCase().includes(q) ||
        p.client.toLowerCase().includes(q)
      );
    });
  }, [query, statusFilter]);

  const columns: readonly DataTableColumn<DemoProjectRecord>[] = useMemo(
    () => [
      {
        key: "code",
        header: "Job ID",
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
        header: "Job & Account",
        sortable: true,
        sortValue: (r) => r.title,
        render: (r) => (
          <div>
            <p className="font-medium text-adx-primary">{r.title}</p>
            <p className="text-[11px] text-adx-secondary">
              {r.client} · {r.owner}
            </p>
          </div>
        ),
      },
      {
        key: "phase",
        header: "Stage Gate",
        render: (r) => (
          <div className="w-32">
            <TimelineBar
              stages={PROJECT_STAGES}
              activeStageIndex={r.stageIndex}
              moduleId="projects"
              status={r.status}
            />
            <p className="mt-1 font-mono text-[10px] text-adx-secondary">
              {r.stage}
            </p>
          </div>
        ),
      },
      {
        key: "progress",
        header: "Completion",
        align: "right",
        sortable: true,
        sortValue: (r) => r.progress,
        render: (r) => (
          <span className="font-mono text-xs font-semibold tabular-nums text-adx-primary">
            {r.progress}%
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
              <ModuleBadge moduleId="projects" />
              <span className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
                Execution Schedule &amp; Stage-Gate Control
              </span>
            </div>
            <h2 className="mt-1 text-lg font-bold tracking-tight text-adx-primary sm:text-xl">
              Projects &amp; Production Timeline
            </h2>
          </div>

          <div className="flex items-center gap-2">
            <div
              role="group"
              aria-label="Project workspace view mode"
              className="inline-flex rounded-[3px] border border-adx-border bg-adx-bg p-0.5"
            >
              <button
                type="button"
                onClick={() => setMode("timeline")}
                aria-pressed={mode === "timeline"}
                className={`inline-flex items-center gap-1.5 rounded-[2px] px-2.5 py-1 font-mono text-[10px] uppercase tracking-wider transition-colors ${
                  mode === "timeline"
                    ? "bg-adx-muted text-adx-gold"
                    : "text-adx-secondary hover:text-adx-primary"
                }`}
              >
                <GanttChart className="h-3 w-3" aria-hidden="true" />
                <span>Timeline</span>
              </button>
              <button
                type="button"
                onClick={() => setMode("register")}
                aria-pressed={mode === "register"}
                className={`inline-flex items-center gap-1.5 rounded-[2px] px-2.5 py-1 font-mono text-[10px] uppercase tracking-wider transition-colors ${
                  mode === "register"
                    ? "bg-adx-muted text-adx-gold"
                    : "text-adx-secondary hover:text-adx-primary"
                }`}
              >
                <Table2 className="h-3 w-3" aria-hidden="true" />
                <span>Register</span>
              </button>
            </div>

            <button
              type="button"
              disabled
              title="Available once Projects service is connected"
              className="hidden h-8 cursor-not-allowed items-center gap-1.5 rounded-[3px] border border-adx-border bg-adx-muted px-3 font-mono text-[10px] uppercase tracking-wider text-adx-secondary opacity-70 sm:inline-flex"
            >
              <Lock className="h-3 w-3" aria-hidden="true" />
              <span>Create Job (Future)</span>
            </button>
          </div>
        </div>

        <div className="mt-3">
          <DemoNotice
            compact
            message="Demonstration production jobs across 5 fabrication gates. Switch between Timeline and Register views or click any job to inspect deliverables."
          />
        </div>
      </section>

      <FilterToolbar
        searchQuery={query}
        onSearchChange={setQuery}
        searchPlaceholder="Filter jobs by ID, title, or client..."
        filterLabel="Filter project status"
        options={filterOptions}
        activeFilter={statusFilter}
        onFilterChange={setStatusFilter}
        totalCount={DEMO_ACTIVE_PROJECTS.length}
        filteredCount={filtered.length}
        onReset={() => {
          setQuery("");
          setStatusFilter("all");
        }}
      />

      {mode === "timeline" ? (
        <div className="border-b border-adx-border bg-adx-card">
          {viewState === "loading" ? (
            <StateView variant="loading" rows={4} />
          ) : viewState === "error" ? (
            <div className="p-4 sm:p-6">
              <StateView variant="error" onRetry={() => setViewState("demo")} />
            </div>
          ) : viewState === "empty" || filtered.length === 0 ? (
            <div className="p-4 sm:p-6">
              <StateView
                variant="empty"
                title="No Scheduled Jobs"
                description="Adjust active filters or connect the Projects service."
              />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <div className="min-w-[760px]">
                {/* Timeline Column Headers */}
                <div className="grid grid-cols-12 border-b border-adx-border bg-adx-muted px-4 py-2.5 font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-adx-secondary sm:px-6">
                  <div className="col-span-4">Job &amp; Target Window</div>
                  <div className="col-span-6 grid grid-cols-5 gap-1 text-center">
                    {PROJECT_STAGES.map((s) => (
                      <span key={s}>{s}</span>
                    ))}
                  </div>
                  <div className="col-span-2 text-right">Status</div>
                </div>

                {/* Timeline Rows */}
                <ul className="divide-y divide-adx-border">
                  {filtered.map((project) => {
                    const selected = inspectorRecord?.id === project.id;
                    return (
                      <li key={project.id}>
                        <button
                          type="button"
                          onClick={() => openInspector(toProjectInspector(project))}
                          className={`grid w-full grid-cols-12 items-center gap-3 px-4 py-4 text-left transition-colors hover:bg-adx-muted/50 sm:px-6 ${
                            selected
                              ? "bg-adx-muted/80 shadow-[inset_2px_0_0_0_var(--adx-gold)]"
                              : ""
                          }`}
                        >
                          <div className="col-span-4 min-w-0">
                            <div className="flex items-center gap-2">
                              <span className="font-mono text-xs font-semibold text-adx-gold">
                                {project.code}
                              </span>
                              <span className="font-mono text-[10px] text-adx-secondary">
                                {project.targetWindow}
                              </span>
                            </div>
                            <p className="mt-0.5 truncate text-sm font-medium text-adx-primary">
                              {project.title}
                            </p>
                            <p className="truncate text-[11px] text-adx-secondary">
                              {project.client}
                            </p>
                          </div>

                          <div className="col-span-6 space-y-1.5">
                            <TimelineBar
                              stages={PROJECT_STAGES}
                              activeStageIndex={project.stageIndex}
                              moduleId="projects"
                              status={project.status}
                            />
                            <ProgressIndicator
                              value={project.progress}
                              moduleId="projects"
                              label={`${project.stage} Gate`}
                              showValue
                            />
                          </div>

                          <div className="col-span-2 flex justify-end">
                            <StatusBadge status={project.status} />
                          </div>
                        </button>
                      </li>
                    );
                  })}
                </ul>
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="border-b border-adx-border bg-adx-card">
          <DataTable
            rows={filtered}
            columns={columns}
            getRowId={(r) => r.id}
            caption="Projects production register"
            selectedRowId={inspectorRecord?.id ?? null}
            onRowClick={(r) => openInspector(toProjectInspector(r))}
            viewState={viewState}
            onRecoverError={() => setViewState("demo")}
            onResetFilters={() => {
              setQuery("");
              setStatusFilter("all");
            }}
            renderExpandedRow={(row) => (
              <ul className="space-y-1">
                {row.deliverables.map((del) => (
                  <li key={del} className="text-xs text-adx-primary">
                    · {del}
                  </li>
                ))}
              </ul>
            )}
          />
        </div>
      )}
    </div>
  );
}
