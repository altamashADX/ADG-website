"use client";

import type { ReactNode } from "react";
import { RotateCcw, Search, X } from "lucide-react";

export interface FilterOption {
  value: string;
  label: string;
  count?: number;
}

interface FilterToolbarProps {
  searchQuery?: string;
  onSearchChange?: (value: string) => void;
  searchPlaceholder?: string;
  filterLabel?: string;
  options?: readonly FilterOption[];
  activeFilter?: string;
  onFilterChange?: (value: string) => void;
  totalCount?: number;
  filteredCount?: number;
  onReset?: () => void;
  rightSlot?: ReactNode;
  className?: string;
}

export function FilterToolbar({
  searchQuery = "",
  onSearchChange,
  searchPlaceholder = "Filter records...",
  filterLabel = "Filter",
  options,
  activeFilter,
  onFilterChange,
  totalCount,
  filteredCount,
  onReset,
  rightSlot,
  className = "",
}: FilterToolbarProps) {
  const hasActiveFilter =
    Boolean(searchQuery.trim()) ||
    (Boolean(activeFilter) && activeFilter !== "all");

  return (
    <div
      className={`flex flex-col gap-3 border-b border-adx-border bg-adx-card px-4 py-3 sm:px-5 lg:flex-row lg:items-center lg:justify-between ${className}`}
    >
      <div className="flex flex-col gap-2.5 sm:flex-row sm:flex-wrap sm:items-center">
        {onSearchChange && (
          <div className="relative w-full sm:w-64">
            <Search
              className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-adx-secondary"
              aria-hidden="true"
            />
            <input
              type="search"
              value={searchQuery}
              onChange={(event) => onSearchChange(event.target.value)}
              placeholder={searchPlaceholder}
              aria-label={searchPlaceholder}
              className="h-8 w-full rounded-[3px] border border-adx-border bg-adx-bg pl-8 pr-7 text-xs text-adx-primary placeholder:text-adx-secondary focus:border-adx-gold focus:outline-none"
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => onSearchChange("")}
                aria-label="Clear filter query"
                className="absolute right-1.5 top-1/2 -translate-y-1/2 rounded-[2px] p-0.5 text-adx-secondary hover:text-adx-primary"
              >
                <X className="h-3 w-3" aria-hidden="true" />
              </button>
            )}
          </div>
        )}

        {options && options.length > 0 && onFilterChange && (
          <div
            role="group"
            aria-label={filterLabel}
            className="flex flex-wrap items-center gap-1"
          >
            {options.map((option) => {
              const isSelected = activeFilter === option.value;
              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => onFilterChange(option.value)}
                  aria-pressed={isSelected}
                  className={`inline-flex h-7 items-center gap-1.5 rounded-[3px] border px-2.5 font-mono text-[10px] font-medium uppercase tracking-wider transition-colors ${
                    isSelected
                      ? "border-adx-gold/55 bg-adx-muted text-adx-gold"
                      : "border-adx-border bg-adx-bg text-adx-secondary hover:border-adx-secondary/50 hover:text-adx-primary"
                  }`}
                >
                  <span>{option.label}</span>
                  {typeof option.count === "number" && (
                    <span className="tabular-nums text-[9px] opacity-75">
                      {option.count}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        )}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 lg:justify-end">
        {typeof filteredCount === "number" && typeof totalCount === "number" && (
          <span className="font-mono text-[10px] uppercase tracking-wider tabular-nums text-adx-secondary">
            {filteredCount} / {totalCount} records
          </span>
        )}

        {hasActiveFilter && onReset && (
          <button
            type="button"
            onClick={onReset}
            className="inline-flex h-7 items-center gap-1 rounded-[3px] border border-adx-border bg-adx-muted px-2 font-mono text-[10px] uppercase tracking-wider text-adx-secondary transition-colors hover:border-adx-gold/40 hover:text-adx-primary"
          >
            <RotateCcw className="h-3 w-3" aria-hidden="true" />
            <span>Reset</span>
          </button>
        )}

        {rightSlot}
      </div>
    </div>
  );
}
