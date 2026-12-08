"use client";

import { useMemo, useState } from "react";
import { Folder, Lock } from "lucide-react";
import {
  DEMO_DOCUMENT_RECORDS,
  type DemoDocumentRecord,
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

const FOLDERS: readonly ("All" | DemoDocumentRecord["folder"])[] = [
  "All",
  "Technical Drawings",
  "Contracts",
  "Tender Dossiers",
  "SOPs",
];

function toDocumentInspector(doc: DemoDocumentRecord): InspectorRecord {
  return {
    id: doc.id,
    code: doc.code,
    title: doc.title,
    subtitle: `${doc.folder} · ${doc.revision}`,
    moduleId: "documents",
    status: doc.status,
    isDemo: true,
    sections: [
      {
        heading: "Controlled Record Metadata (Demo)",
        fields: [
          { label: "Document ID", value: doc.code, mono: true },
          { label: "Collection", value: doc.folder },
          { label: "Revision", value: doc.revision, mono: true },
          { label: "Updated", value: doc.updatedLabel, mono: true },
        ],
      },
    ],
    futureActions: [
      { id: "download", label: "Download File" },
      { id: "upload-rev", label: "Upload New Revision" },
    ],
  };
}

export function DocumentsWorkspace() {
  const mod = getModuleById("documents");
  const { viewState, setViewState, openInspector, inspectorRecord } =
    useWorkspace();
  const [folder, setFolder] = useState<"All" | DemoDocumentRecord["folder"]>("All");
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return DEMO_DOCUMENT_RECORDS.filter((doc) => {
      if (folder !== "All" && doc.folder !== folder) return false;
      if (!q) return true;
      return (
        doc.code.toLowerCase().includes(q) ||
        doc.title.toLowerCase().includes(q)
      );
    });
  }, [folder, query]);

  const columns: readonly DataTableColumn<DemoDocumentRecord>[] = useMemo(
    () => [
      {
        key: "code",
        header: "Doc ID",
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
        header: "Title & Collection",
        sortable: true,
        sortValue: (r) => r.title,
        render: (r) => (
          <div>
            <p className="font-medium text-adx-primary">{r.title}</p>
            <p className="text-[11px] text-adx-secondary">{r.folder}</p>
          </div>
        ),
      },
      {
        key: "module",
        header: "Owner",
        render: (r) => <ModuleBadge moduleId={r.ownerModule} minimal />,
      },
      {
        key: "rev",
        header: "Rev",
        render: (r) => (
          <span className="font-mono text-xs text-adx-primary">
            {r.revision}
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
            <ModuleBadge moduleId="documents" />
            <h2 className="mt-1.5 text-lg font-bold tracking-tight text-adx-primary sm:text-xl">
              Controlled Document Repository
            </h2>
          </div>
          <button
            type="button"
            disabled
            className="inline-flex h-8 cursor-not-allowed items-center gap-1.5 rounded-[3px] border border-adx-border bg-adx-muted px-3 font-mono text-[10px] uppercase tracking-wider text-adx-secondary opacity-70"
          >
            <Lock className="h-3 w-3" aria-hidden="true" />
            <span>Upload Revision (Future)</span>
          </button>
        </div>
        <div className="mt-3">
          <DemoNotice compact />
        </div>
      </section>

      {/* Split Directory Tree + Revision Register */}
      <div className="grid grid-cols-1 gap-px border-b border-adx-border bg-adx-border lg:grid-cols-12">
        <aside
          aria-label="Document directories"
          className="bg-adx-sidebar p-3 lg:col-span-3"
        >
          <p className="mb-2 px-2 font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-adx-secondary">
            Collections
          </p>
          <ul className="space-y-0.5">
            {FOLDERS.map((item) => {
              const active = folder === item;
              const count =
                item === "All"
                  ? DEMO_DOCUMENT_RECORDS.length
                  : DEMO_DOCUMENT_RECORDS.filter((d) => d.folder === item).length;
              return (
                <li key={item}>
                  <button
                    type="button"
                    onClick={() => setFolder(item)}
                    className={`flex w-full items-center justify-between rounded-[3px] px-2.5 py-2 text-left text-xs transition-colors ${
                      active
                        ? "bg-adx-muted font-medium text-adx-gold shadow-[inset_2px_0_0_0_var(--adx-gold)]"
                        : "text-adx-secondary hover:bg-adx-hover/60 hover:text-adx-primary"
                    }`}
                  >
                    <span className="flex items-center gap-2">
                      <Folder className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>{item}</span>
                    </span>
                    <span className="font-mono text-[10px] tabular-nums">
                      {count}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </aside>

        <div className="bg-adx-card lg:col-span-9">
          <FilterToolbar
            searchQuery={query}
            onSearchChange={setQuery}
            searchPlaceholder="Search document ID or title..."
            totalCount={DEMO_DOCUMENT_RECORDS.length}
            filteredCount={filtered.length}
            onReset={() => {
              setQuery("");
              setFolder("All");
            }}
          />

          <DataTable
            rows={filtered}
            columns={columns}
            getRowId={(r) => r.id}
            caption="Document repository demonstration table"
            selectedRowId={inspectorRecord?.id ?? null}
            onRowClick={(r) => openInspector(toDocumentInspector(r))}
            viewState={viewState}
            onRecoverError={() => setViewState("demo")}
            onResetFilters={() => {
              setQuery("");
              setFolder("All");
            }}
          />
        </div>
      </div>
    </div>
  );
}
