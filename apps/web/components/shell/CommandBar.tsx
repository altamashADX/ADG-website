"use client";

import Link from "next/link";
import type { CSSProperties } from "react";
import { usePathname } from "next/navigation";
import { ArrowLeft, Menu, PanelLeft, Search } from "lucide-react";
import { getModuleByRoute } from "@/lib/modules";
import {
  BRAND_TOKENS,
  KEYBOARD_SHORTCUTS,
  type WorkspaceViewState,
} from "@/lib/theme";
import { ThemeSwitcher } from "@/components/theme/ThemeSwitcher";
import { useWorkspace } from "./WorkspaceContext";

const VIEW_STATE_OPTIONS: readonly {
  id: WorkspaceViewState;
  label: string;
}[] = [
  { id: "demo", label: "Demo" },
  { id: "empty", label: "Empty" },
  { id: "loading", label: "Load" },
  { id: "error", label: "Error" },
];

export function CommandBar() {
  const pathname = usePathname();
  const activeModule = getModuleByRoute(pathname);
  const style = { "--module-color": activeModule.color } as CSSProperties;

  const {
    viewState,
    setViewState,
    openCommandPalette,
    toggleSidebarCollapsed,
    setMobileNavOpen,
    inspectorRecord,
    backContext,
  } = useWorkspace();

  return (
    <header className="sticky top-0 z-30 flex h-14 shrink-0 items-center justify-between gap-3 border-b border-adx-border bg-adx-sidebar px-3 sm:px-5">
      {/* Left: Navigation toggle, Back context, Module breadcrumb */}
      <div className="flex min-w-0 items-center gap-2.5">
        <button
          type="button"
          onClick={() => setMobileNavOpen(true)}
          aria-label="Open navigation menu"
          className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-[3px] border border-adx-border bg-adx-muted text-adx-primary transition-colors hover:border-adx-gold/50 md:hidden"
        >
          <Menu className="h-4 w-4" aria-hidden="true" />
        </button>

        <button
          type="button"
          onClick={toggleSidebarCollapsed}
          aria-label="Toggle module rail"
          title={`Toggle navigation rail (${KEYBOARD_SHORTCUTS.toggleSidebar})`}
          className="hidden h-8 w-8 shrink-0 items-center justify-center rounded-[3px] border border-adx-border bg-adx-muted text-adx-secondary transition-colors hover:border-adx-gold/50 hover:text-adx-primary md:inline-flex"
        >
          <PanelLeft className="h-3.5 w-3.5" aria-hidden="true" />
        </button>

        {backContext && (
          <Link
            href={backContext.href}
            className="hidden items-center gap-1 rounded-[3px] border border-adx-border bg-adx-muted px-2 py-1 font-mono text-[10px] uppercase tracking-wider text-adx-secondary transition-colors hover:border-adx-gold/40 hover:text-adx-gold sm:inline-flex"
          >
            <ArrowLeft className="h-3 w-3" aria-hidden="true" />
            <span>{backContext.label}</span>
          </Link>
        )}

        <span
          style={style}
          className="adx-module-indicator hidden h-6 w-[3px] shrink-0 rounded-[1px] sm:block"
          aria-hidden="true"
        />

        <nav aria-label="Breadcrumb" className="min-w-0">
          <ol className="flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-[0.14em] text-adx-secondary">
            <li className="hidden sm:inline">
              <Link
                href="/os"
                className="text-adx-gold transition-opacity hover:opacity-80"
              >
                {BRAND_TOKENS.brand}
              </Link>
            </li>
            <li className="hidden sm:inline" aria-hidden="true">
              /
            </li>
            <li className="hidden md:inline">{activeModule.group}</li>
            <li className="hidden md:inline" aria-hidden="true">
              /
            </li>
            <li className="truncate font-sans text-sm font-bold normal-case tracking-[-0.015em] text-adx-primary">
              {activeModule.name}
            </li>
            {inspectorRecord && (
              <>
                <li aria-hidden="true">/</li>
                <li className="hidden truncate text-adx-gold lg:inline">
                  {inspectorRecord.code}
                </li>
              </>
            )}
          </ol>
        </nav>
      </div>

      {/* Right: Command Palette trigger, State Inspector, Theme Switcher, Org Marker */}
      <div className="flex shrink-0 items-center gap-2">
        <button
          type="button"
          onClick={openCommandPalette}
          aria-label="Open command palette"
          className="inline-flex h-8 items-center gap-2 rounded-[3px] border border-adx-border bg-adx-bg px-2.5 text-xs text-adx-secondary transition-colors hover:border-adx-gold/50 hover:text-adx-primary focus-visible:outline-2 focus-visible:outline-adx-gold"
        >
          <Search className="h-3.5 w-3.5 text-adx-gold" aria-hidden="true" />
          <span className="hidden lg:inline">Command...</span>
          <kbd className="hidden rounded-[2px] border border-adx-border bg-adx-muted px-1.5 py-0.5 font-mono text-[9px] text-adx-secondary sm:inline">
            {KEYBOARD_SHORTCUTS.commandPalette}
          </kbd>
        </button>

        {/* System UI State Inspector */}
        <div
          role="group"
          aria-label="Inspect system UI state"
          className="hidden items-center rounded-[3px] border border-adx-border bg-adx-bg p-0.5 xl:inline-flex"
        >
          {VIEW_STATE_OPTIONS.map((option) => {
            const active = viewState === option.id;
            return (
              <button
                key={option.id}
                type="button"
                onClick={() => setViewState(option.id)}
                aria-pressed={active}
                className={`rounded-[2px] px-2 py-1 font-mono text-[9px] font-medium uppercase tracking-wider transition-colors ${
                  active
                    ? "bg-adx-muted text-adx-gold"
                    : "text-adx-secondary hover:text-adx-primary"
                }`}
              >
                {option.label}
              </button>
            );
          })}
        </div>

        <ThemeSwitcher compact />

        <div
          className="hidden h-8 items-center gap-2 border-l border-adx-border pl-2.5 sm:inline-flex"
          title={`${BRAND_TOKENS.organisation} · ${BRAND_TOKENS.fullBrand}`}
        >
          <span className="flex h-6 w-6 items-center justify-center rounded-[2px] border border-adx-border bg-adx-muted font-mono text-[10px] font-bold tracking-wider text-adx-gold">
            AD
          </span>
          <span className="hidden text-[11px] font-medium text-adx-secondary 2xl:inline">
            {BRAND_TOKENS.organisation}
          </span>
        </div>
      </div>
    </header>
  );
}
