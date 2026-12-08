"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import {
  ArrowRight,
  CornerDownLeft,
  Moon,
  PanelLeft,
  Search,
  Sun,
  Terminal,
  X,
} from "lucide-react";
import { MODULE_REGISTRY, type ModuleId } from "@/lib/modules";
import { useTheme } from "@/components/theme/ThemeProvider";
import { ModuleIcon } from "@/components/ui/ModuleIcon";
import { useWorkspace } from "./WorkspaceContext";

interface PaletteCommand {
  id: string;
  category: "MODULES" | "SYSTEM COMMANDS";
  label: string;
  detail: string;
  keywords: string;
  moduleId?: ModuleId;
  shortcut?: string;
  execute: () => void;
}

export function CommandPalette() {
  const router = useRouter();
  const pathname = usePathname();
  const { theme, toggleTheme } = useTheme();
  const {
    commandPaletteOpen,
    closeCommandPalette,
    setViewState,
    toggleSidebarCollapsed,
  } = useWorkspace();

  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!commandPaletteOpen) return;
    const frame = window.requestAnimationFrame(() => {
      setQuery("");
      setActiveIndex(0);
      inputRef.current?.focus();
    });
    return () => window.cancelAnimationFrame(frame);
  }, [commandPaletteOpen]);

  const commands = useMemo<PaletteCommand[]>(() => {
    const moduleCommands: PaletteCommand[] = MODULE_REGISTRY.map((mod) => ({
      id: `nav-${mod.id}`,
      category: "MODULES",
      label: mod.name,
      detail: `${mod.group} · ${mod.route}`,
      keywords: `${mod.name} ${mod.navLabel} ${mod.group} ${mod.route} ${mod.description}`,
      moduleId: mod.id,
      shortcut: pathname === mod.route ? "ACTIVE" : undefined,
      execute: () => {
        closeCommandPalette();
        router.push(mod.route);
      },
    }));

    const systemCommands: PaletteCommand[] = [
      {
        id: "sys-theme",
        category: "SYSTEM COMMANDS",
        label: `Switch to ${theme === "dark" ? "Light" : "Dark"} Theme`,
        detail: "Persist theme preference across ADX OS",
        keywords: "theme dark light appearance mode sun moon",
        execute: () => {
          toggleTheme();
          closeCommandPalette();
        },
      },
      {
        id: "sys-sidebar",
        category: "SYSTEM COMMANDS",
        label: "Toggle Navigation Rail",
        detail: "Expand or collapse left module rail",
        keywords: "sidebar rail collapse expand navigation",
        shortcut: "[",
        execute: () => {
          toggleSidebarCollapsed();
          closeCommandPalette();
        },
      },
      {
        id: "sys-state-demo",
        category: "SYSTEM COMMANDS",
        label: "Set Workspace State: Demo Dataset",
        detail: "Inspect structured demonstration records",
        keywords: "demo preview sample state data",
        execute: () => {
          setViewState("demo");
          closeCommandPalette();
        },
      },
      {
        id: "sys-state-empty",
        category: "SYSTEM COMMANDS",
        label: "Set Workspace State: Empty",
        detail: "Inspect unpopulated state before backend integration",
        keywords: "empty state clear reset",
        execute: () => {
          setViewState("empty");
          closeCommandPalette();
        },
      },
      {
        id: "sys-state-loading",
        category: "SYSTEM COMMANDS",
        label: "Set Workspace State: Loading Skeleton",
        detail: "Inspect operational table and panel loading feedback",
        keywords: "loading skeleton state spinner",
        execute: () => {
          setViewState("loading");
          closeCommandPalette();
        },
      },
      {
        id: "sys-state-error",
        category: "SYSTEM COMMANDS",
        label: "Set Workspace State: Error Recovery",
        detail: "Inspect module error recovery state",
        keywords: "error failure state recovery",
        execute: () => {
          setViewState("error");
          closeCommandPalette();
        },
      },
    ];

    return [...moduleCommands, ...systemCommands];
  }, [
    closeCommandPalette,
    pathname,
    router,
    setViewState,
    theme,
    toggleSidebarCollapsed,
    toggleTheme,
  ]);

  const filteredCommands = useMemo(() => {
    const trimmed = query.trim().toLowerCase();
    if (!trimmed) return commands;
    return commands.filter(
      (cmd) =>
        cmd.label.toLowerCase().includes(trimmed) ||
        cmd.detail.toLowerCase().includes(trimmed) ||
        cmd.keywords.toLowerCase().includes(trimmed),
    );
  }, [commands, query]);

  const safeIndex =
    filteredCommands.length === 0
      ? -1
      : Math.min(activeIndex, filteredCommands.length - 1);

  if (!commandPaletteOpen) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="ADXverse Command Palette"
      className="fixed inset-0 z-50 flex items-start justify-center px-4 pt-16 sm:pt-24"
    >
      <div
        className="fixed inset-0 bg-[var(--adx-scrim)]"
        onClick={closeCommandPalette}
        aria-hidden="true"
      />

      <div className="relative z-10 w-full max-w-2xl overflow-hidden rounded-[4px] border border-adx-border bg-adx-card shadow-2xl">
        <div className="h-[2px] w-full bg-adx-gold" aria-hidden="true" />

        <div className="flex items-center gap-3 border-b border-adx-border bg-adx-sidebar px-4 py-3">
          <Search
            className="h-4 w-4 shrink-0 text-adx-gold"
            aria-hidden="true"
          />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              setActiveIndex(0);
            }}
            onKeyDown={(event) => {
              if (event.key === "ArrowDown") {
                event.preventDefault();
                if (filteredCommands.length > 0) {
                  setActiveIndex((prev) => (prev + 1) % filteredCommands.length);
                }
              } else if (event.key === "ArrowUp") {
                event.preventDefault();
                if (filteredCommands.length > 0) {
                  setActiveIndex(
                    (prev) =>
                      (prev - 1 + filteredCommands.length) %
                      filteredCommands.length,
                  );
                }
              } else if (event.key === "Enter" && safeIndex >= 0) {
                event.preventDefault();
                filteredCommands[safeIndex]?.execute();
              }
            }}
            placeholder="Jump to module, toggle theme, or switch workspace state..."
            aria-label="Search commands and modules"
            className="w-full bg-transparent text-sm text-adx-primary placeholder:text-adx-secondary focus:outline-none"
          />
          <button
            type="button"
            onClick={closeCommandPalette}
            aria-label="Close command palette"
            className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-[2px] border border-adx-border text-adx-secondary hover:text-adx-primary"
          >
            <X className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>

        <div className="max-h-[380px] overflow-y-auto divide-y divide-adx-border">
          {filteredCommands.length === 0 ? (
            <div className="px-4 py-8 text-center">
              <p className="text-sm font-medium text-adx-primary">
                No matching modules or commands
              </p>
              <p className="mt-1 text-xs text-adx-secondary">
                Live entity search across clients, jobs, and invoices is a
                future backend capability.
              </p>
            </div>
          ) : (
            (["MODULES", "SYSTEM COMMANDS"] as const).map((category) => {
              const items = filteredCommands.filter(
                (item) => item.category === category,
              );
              if (items.length === 0) return null;
              return (
                <div key={category} className="py-2">
                  <p className="px-4 py-1 font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-adx-secondary">
                    {category}
                  </p>
                  <ul>
                    {items.map((item) => {
                      const flatIndex = filteredCommands.indexOf(item);
                      const isHighlighted = flatIndex === safeIndex;

                      return (
                        <li key={item.id}>
                          <button
                            type="button"
                            onMouseEnter={() => setActiveIndex(flatIndex)}
                            onClick={item.execute}
                            className={`flex w-full items-center justify-between gap-3 px-4 py-2 text-left transition-colors ${
                              isHighlighted
                                ? "bg-adx-muted shadow-[inset_2px_0_0_0_var(--adx-gold)]"
                                : "hover:bg-adx-muted/50"
                            }`}
                          >
                            <div className="flex min-w-0 items-center gap-3">
                              {item.moduleId ? (
                                <ModuleIcon
                                  moduleId={item.moduleId}
                                  size="sm"
                                  variant="plain"
                                />
                              ) : item.id === "sys-theme" ? (
                                theme === "dark" ? (
                                  <Sun
                                    className="h-4 w-4 text-adx-gold"
                                    aria-hidden="true"
                                  />
                                ) : (
                                  <Moon
                                    className="h-4 w-4 text-adx-gold"
                                    aria-hidden="true"
                                  />
                                )
                              ) : item.id === "sys-sidebar" ? (
                                <PanelLeft
                                  className="h-4 w-4 text-adx-secondary"
                                  aria-hidden="true"
                                />
                              ) : (
                                <Terminal
                                  className="h-4 w-4 text-adx-secondary"
                                  aria-hidden="true"
                                />
                              )}

                              <div className="min-w-0">
                                <p className="truncate text-xs font-medium text-adx-primary">
                                  {item.label}
                                </p>
                                <p className="truncate font-mono text-[10px] text-adx-secondary">
                                  {item.detail}
                                </p>
                              </div>
                            </div>

                            <div className="flex shrink-0 items-center gap-2">
                              {item.shortcut && (
                                <span className="rounded-[2px] border border-adx-border bg-adx-bg px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-wider text-adx-gold">
                                  {item.shortcut}
                                </span>
                              )}
                              {isHighlighted && (
                                <ArrowRight
                                  className="h-3.5 w-3.5 text-adx-gold"
                                  aria-hidden="true"
                                />
                              )}
                            </div>
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              );
            })
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-adx-border bg-adx-sidebar px-4 py-2 font-mono text-[10px] text-adx-secondary">
          <span>
            Future capability: Live search across CRM, Quotations, Jobs &amp;
            Invoices
          </span>
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1">
              <CornerDownLeft className="h-3 w-3" aria-hidden="true" />
              Select
            </span>
            <span>ESC Close</span>
          </div>
        </div>
      </div>
    </div>
  );
}
