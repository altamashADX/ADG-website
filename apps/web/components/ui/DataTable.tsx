"use client";

import { Fragment, useMemo, useState, type ReactNode } from "react";
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  ChevronDown,
  ChevronRight,
} from "lucide-react";
import type { WorkspaceViewState } from "@/lib/theme";
import { StateView } from "./StateView";

export interface DataTableColumn<T> {
  key: string;
  header: string;
  align?: "left" | "right";
  sortable?: boolean;
  sortValue?: (row: T) => string | number;
  widthClass?: string;
  render: (row: T) => ReactNode;
}

type SortDirection = "asc" | "desc" | null;

interface DataTableProps<T> {
  rows: readonly T[];
  columns: readonly DataTableColumn<T>[];
  getRowId: (row: T) => string;
  caption?: string;
  selectedRowId?: string | null;
  onRowClick?: (row: T) => void;
  renderExpandedRow?: (row: T) => ReactNode;
  renderMobileRow?: (row: T, isExpanded: boolean, toggleExpand: () => void) => ReactNode;
  maxHeightClassName?: string;
  viewState?: WorkspaceViewState;
  emptyTitle?: string;
  emptyDescription?: string;
  onResetFilters?: () => void;
  onRecoverError?: () => void;
}

export function DataTable<T>({
  rows,
  columns,
  getRowId,
  caption,
  selectedRowId,
  onRowClick,
  renderExpandedRow,
  renderMobileRow,
  maxHeightClassName = "max-h-[460px]",
  viewState = "demo",
  emptyTitle,
  emptyDescription,
  onResetFilters,
  onRecoverError,
}: DataTableProps<T>) {
  const [sortKey, setSortKey] = useState<string | null>(null);
  const [sortDir, setSortDir] = useState<SortDirection>(null);
  const [expandedIds, setExpandedIds] = useState<Record<string, boolean>>({});

  const toggleExpand = (id: string) => {
    setExpandedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const handleSort = (column: DataTableColumn<T>) => {
    if (!column.sortable || !column.sortValue) return;
    if (sortKey !== column.key) {
      setSortKey(column.key);
      setSortDir("asc");
    } else if (sortDir === "asc") {
      setSortDir("desc");
    } else {
      setSortKey(null);
      setSortDir(null);
    }
  };

  const sortedRows = useMemo(() => {
    if (!sortKey || !sortDir) return rows;
    const column = columns.find((col) => col.key === sortKey);
    if (!column?.sortValue) return rows;
    const getter = column.sortValue;
    return [...rows].sort((a, b) => {
      const aVal = getter(a);
      const bVal = getter(b);
      if (typeof aVal === "number" && typeof bVal === "number") {
        return sortDir === "asc" ? aVal - bVal : bVal - aVal;
      }
      const aStr = String(aVal);
      const bStr = String(bVal);
      return sortDir === "asc"
        ? aStr.localeCompare(bStr)
        : bStr.localeCompare(aStr);
    });
  }, [columns, rows, sortDir, sortKey]);

  if (viewState === "loading") {
    return <StateView variant="loading" rows={4} />;
  }

  if (viewState === "error") {
    return <StateView variant="error" onRetry={onRecoverError} />;
  }

  if (viewState === "empty" || sortedRows.length === 0) {
    return (
      <StateView
        variant="empty"
        title={emptyTitle ?? "No Matching Records"}
        description={
          emptyDescription ??
          "Adjust your active search or filter criteria, or connect live module data."
        }
        action={
          onResetFilters ? (
            <button
              type="button"
              onClick={onResetFilters}
              className="rounded-[3px] border border-adx-border bg-adx-card px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider text-adx-primary transition-colors hover:border-adx-gold/50 hover:text-adx-gold"
            >
              Reset Filters
            </button>
          ) : undefined
        }
      />
    );
  }

  const hasExpandable = Boolean(renderExpandedRow);

  return (
    <div className="w-full">
      {/* Desktop & Tablet sticky-header table */}
      <div className={`hidden overflow-auto md:block ${maxHeightClassName}`}>
        <table className="w-full border-collapse text-left">
          {caption && <caption className="sr-only">{caption}</caption>}
          <thead className="sticky top-0 z-10 border-b border-adx-border bg-adx-muted">
            <tr>
              {hasExpandable && (
                <th scope="col" className="w-9 px-3 py-2.5">
                  <span className="sr-only">Expand row</span>
                </th>
              )}
              {columns.map((column) => {
                const isSorted = sortKey === column.key && sortDir !== null;
                const ariaSort = isSorted
                  ? sortDir === "asc"
                    ? "ascending"
                    : "descending"
                  : column.sortable
                    ? "none"
                    : undefined;

                return (
                  <th
                    key={column.key}
                    scope="col"
                    aria-sort={ariaSort}
                    className={`px-3.5 py-2.5 font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-adx-secondary ${
                      column.align === "right" ? "text-right" : "text-left"
                    } ${column.widthClass ?? ""}`}
                  >
                    {column.sortable && column.sortValue ? (
                      <button
                        type="button"
                        onClick={() => handleSort(column)}
                        className={`inline-flex items-center gap-1.5 uppercase transition-colors hover:text-adx-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-adx-gold ${
                          isSorted ? "text-adx-gold" : ""
                        }`}
                      >
                        <span>{column.header}</span>
                        {isSorted ? (
                          sortDir === "asc" ? (
                            <ArrowUp className="h-3 w-3" aria-hidden="true" />
                          ) : (
                            <ArrowDown className="h-3 w-3" aria-hidden="true" />
                          )
                        ) : (
                          <ArrowUpDown
                            className="h-3 w-3 opacity-50"
                            aria-hidden="true"
                          />
                        )}
                      </button>
                    ) : (
                      column.header
                    )}
                  </th>
                );
              })}
            </tr>
          </thead>

          <tbody className="divide-y divide-adx-border bg-adx-card">
            {sortedRows.map((row) => {
              const id = getRowId(row);
              const isExpanded = Boolean(expandedIds[id]);
              const isSelected = selectedRowId === id;

              return (
                <Fragment key={id}>
                  <tr
                    tabIndex={onRowClick ? 0 : undefined}
                    onClick={onRowClick ? () => onRowClick(row) : undefined}
                    onKeyDown={
                      onRowClick
                        ? (event) => {
                            if (event.key === "Enter" || event.key === " ") {
                              event.preventDefault();
                              onRowClick(row);
                            }
                          }
                        : undefined
                    }
                    className={`transition-colors ${
                      onRowClick
                        ? "cursor-pointer hover:bg-adx-muted/60 focus-visible:bg-adx-muted/70 focus-visible:outline-none"
                        : ""
                    } ${
                      isSelected
                        ? "bg-adx-muted/80 shadow-[inset_2px_0_0_0_var(--adx-gold)]"
                        : ""
                    }`}
                  >
                    {hasExpandable && (
                      <td className="px-3 py-3 align-middle">
                        <button
                          type="button"
                          aria-expanded={isExpanded}
                          aria-label={
                            isExpanded ? "Collapse row details" : "Expand row details"
                          }
                          onClick={(event) => {
                            event.stopPropagation();
                            toggleExpand(id);
                          }}
                          className="inline-flex h-6 w-6 items-center justify-center rounded-[3px] border border-transparent text-adx-secondary transition-colors hover:border-adx-border hover:bg-adx-bg hover:text-adx-primary focus-visible:outline-2 focus-visible:outline-adx-gold"
                        >
                          {isExpanded ? (
                            <ChevronDown className="h-3.5 w-3.5 text-adx-gold" aria-hidden="true" />
                          ) : (
                            <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                          )}
                        </button>
                      </td>
                    )}

                    {columns.map((column) => (
                      <td
                        key={column.key}
                        className={`px-3.5 py-3 align-middle text-xs ${
                          column.align === "right"
                            ? "text-right font-mono tabular-nums"
                            : "text-left"
                        }`}
                      >
                        {column.render(row)}
                      </td>
                    ))}
                  </tr>

                  {hasExpandable && isExpanded && renderExpandedRow && (
                    <tr className="bg-adx-bg/70">
                      <td
                        colSpan={columns.length + 1}
                        className="border-t border-adx-border/60 px-5 py-3.5"
                      >
                        {renderExpandedRow(row)}
                      </td>
                    </tr>
                  )}
                </Fragment>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Mobile responsive structured row list (< md) */}
      <ul className="divide-y divide-adx-border md:hidden">
        {sortedRows.map((row) => {
          const id = getRowId(row);
          const isExpanded = Boolean(expandedIds[id]);
          const isSelected = selectedRowId === id;

          if (renderMobileRow) {
            return (
              <li
                key={id}
                className={
                  isSelected
                    ? "bg-adx-muted/70 shadow-[inset_2px_0_0_0_var(--adx-gold)]"
                    : "bg-adx-card"
                }
              >
                {renderMobileRow(row, isExpanded, () => toggleExpand(id))}
              </li>
            );
          }

          return (
            <li
              key={id}
              className={`px-4 py-3.5 ${
                isSelected
                  ? "bg-adx-muted/70 shadow-[inset_2px_0_0_0_var(--adx-gold)]"
                  : "bg-adx-card"
              }`}
            >
              {onRowClick ? (
                <button
                  type="button"
                  onClick={() => onRowClick(row)}
                  className="w-full space-y-2 rounded-[2px] text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-adx-gold"
                >
                  {columns.map((column) => (
                    <div
                      key={column.key}
                      className="flex items-baseline justify-between gap-3 text-xs"
                    >
                      <span className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
                        {column.header}
                      </span>
                      <div className="text-right">{column.render(row)}</div>
                    </div>
                  ))}
                </button>
              ) : (
                <div className="space-y-2">
                  {columns.map((column) => (
                    <div
                      key={column.key}
                      className="flex items-baseline justify-between gap-3 text-xs"
                    >
                      <span className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
                        {column.header}
                      </span>
                      <div className="text-right">{column.render(row)}</div>
                    </div>
                  ))}
                </div>
              )}
              {hasExpandable && (
                <div className="mt-2.5 border-t border-adx-border/70 pt-2">
                  <button
                    type="button"
                    aria-expanded={isExpanded}
                    onClick={() => toggleExpand(id)}
                    className="inline-flex items-center gap-1 font-mono text-[10px] uppercase tracking-wider text-adx-gold focus-visible:outline-2 focus-visible:outline-adx-gold"
                  >
                    {isExpanded ? (
                      <ChevronDown className="h-3 w-3" aria-hidden="true" />
                    ) : (
                      <ChevronRight className="h-3 w-3" aria-hidden="true" />
                    )}
                    <span>{isExpanded ? "Hide Details" : "Show Details"}</span>
                  </button>
                  {isExpanded && renderExpandedRow && (
                    <div className="mt-2">{renderExpandedRow(row)}</div>
                  )}
                </div>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
