"use client";

import { Moon, Sun } from "lucide-react";
import { MODULE_REGISTRY } from "@/lib/modules";
import { STATUS_REGISTRY, type OperationalStatus } from "@/lib/statuses";
import { BRAND_TOKENS, THEME_PALETTES } from "@/lib/theme";
import { useTheme } from "@/components/theme/ThemeProvider";
import { ModuleBadge } from "@/components/ui/ModuleBadge";
import { StatusBadge } from "@/components/ui/StatusBadge";

const STATUS_KEYS = Object.keys(STATUS_REGISTRY) as OperationalStatus[];

export function SettingsView() {
  const { theme, setTheme, mounted } = useTheme();
  const activePalette = THEME_PALETTES[theme];

  return (
    <div className="w-full divide-y divide-adx-border">
      {/* Appearance & Theme Preferences */}
      <section
        aria-labelledby="appearance-heading"
        className="bg-adx-card"
      >
        <div className="relative border-b border-adx-border px-4 py-4 sm:px-6">
          <div
            className="absolute inset-y-0 left-0 w-[3px] bg-adx-gold"
            aria-hidden="true"
          />
          <p className="font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-adx-gold">
            {BRAND_TOKENS.brand} System Configuration
          </p>
          <h2
            id="appearance-heading"
            className="mt-1 text-lg font-bold tracking-[-0.015em] text-adx-primary sm:text-xl"
          >
            Appearance &amp; Theme Preference
          </h2>
          <p className="mt-1 text-xs leading-relaxed text-adx-secondary">
            Theme selection persists locally in your browser and restores before
            first paint to prevent visual flash.
          </p>
        </div>

        <div className="p-4 sm:p-6">
          <div className="grid grid-cols-1 gap-px overflow-hidden border border-adx-border bg-adx-border sm:grid-cols-2">
            <button
              type="button"
              onClick={() => setTheme("dark")}
              aria-pressed={mounted ? theme === "dark" : true}
              className={`flex items-start justify-between gap-3 p-4 text-left transition-colors focus-visible:outline-2 focus-visible:outline-adx-gold ${
                theme === "dark"
                  ? "bg-adx-muted shadow-[inset_2px_0_0_0_var(--adx-gold)]"
                  : "bg-adx-card hover:bg-adx-hover/50"
              }`}
            >
              <div className="flex items-start gap-3">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[3px] border border-adx-border bg-adx-bg">
                  <Moon className="h-4 w-4 text-adx-gold" aria-hidden="true" />
                </span>
                <div>
                  <p className="text-sm font-semibold text-adx-primary">
                    Dark Mode (Default)
                  </p>
                  <p className="mt-0.5 font-mono text-[11px] text-adx-secondary">
                    Obsidian {THEME_PALETTES.dark.background} · Graphite{" "}
                    {THEME_PALETTES.dark.card} · Gold{" "}
                    {THEME_PALETTES.dark.brandAccent}
                  </p>
                </div>
              </div>
              {mounted && theme === "dark" && (
                <StatusBadge status="approved" label="Active" />
              )}
            </button>

            <button
              type="button"
              onClick={() => setTheme("light")}
              aria-pressed={mounted ? theme === "light" : false}
              className={`flex items-start justify-between gap-3 p-4 text-left transition-colors focus-visible:outline-2 focus-visible:outline-adx-gold ${
                theme === "light"
                  ? "bg-adx-muted shadow-[inset_2px_0_0_0_var(--adx-gold)]"
                  : "bg-adx-card hover:bg-adx-hover/50"
              }`}
            >
              <div className="flex items-start gap-3">
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[3px] border border-adx-border bg-adx-bg">
                  <Sun className="h-4 w-4 text-adx-gold" aria-hidden="true" />
                </span>
                <div>
                  <p className="text-sm font-semibold text-adx-primary">
                    Light Mode
                  </p>
                  <p className="mt-0.5 font-mono text-[11px] text-adx-secondary">
                    Surface {THEME_PALETTES.light.background} · Panel{" "}
                    {THEME_PALETTES.light.card} · Ink{" "}
                    {THEME_PALETTES.light.textPrimary}
                  </p>
                </div>
              </div>
              {mounted && theme === "light" && (
                <StatusBadge status="approved" label="Active" />
              )}
            </button>
          </div>

          <div className="mt-4 grid grid-cols-2 gap-px overflow-hidden border border-adx-border bg-adx-border sm:grid-cols-4">
            <div className="bg-adx-muted/60 px-3.5 py-2.5">
              <p className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
                Platform
              </p>
              <p className="mt-0.5 font-mono text-xs font-semibold text-adx-primary">
                {BRAND_TOKENS.name} v{BRAND_TOKENS.version}
              </p>
            </div>
            <div className="bg-adx-muted/60 px-3.5 py-2.5">
              <p className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
                Background
              </p>
              <p className="mt-0.5 font-mono text-xs font-semibold text-adx-primary">
                {activePalette.background}
              </p>
            </div>
            <div className="bg-adx-muted/60 px-3.5 py-2.5">
              <p className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
                Surface / Card
              </p>
              <p className="mt-0.5 font-mono text-xs font-semibold text-adx-primary">
                {activePalette.card}
              </p>
            </div>
            <div className="bg-adx-muted/60 px-3.5 py-2.5">
              <p className="font-mono text-[10px] uppercase tracking-wider text-adx-secondary">
                Elevated / Border
              </p>
              <p className="mt-0.5 font-mono text-xs font-semibold text-adx-primary">
                {activePalette.elevated} · {activePalette.border}
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Centralised Module Colour Registry */}
      <section aria-labelledby="module-tokens-heading" className="bg-adx-card">
        <div className="border-b border-adx-border px-4 py-3.5 sm:px-6">
          <p className="font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-adx-secondary">
            Centralised Registry
          </p>
          <h2
            id="module-tokens-heading"
            className="mt-0.5 text-base font-bold tracking-tight text-adx-primary"
          >
            Module Colour System
          </h2>
        </div>

        <div className="grid grid-cols-1 gap-px bg-adx-border sm:grid-cols-2 lg:grid-cols-3">
          {MODULE_REGISTRY.map((mod) => (
            <div
              key={mod.id}
              className="flex items-center justify-between gap-3 bg-adx-card px-4 py-3 sm:px-6"
            >
              <ModuleBadge moduleId={mod.id} />
              <span className="font-mono text-[11px] text-adx-secondary">
                {mod.color}
              </span>
            </div>
          ))}
        </div>
      </section>

      {/* Operational Status Registry */}
      <section aria-labelledby="status-tokens-heading" className="bg-adx-card">
        <div className="border-b border-adx-border px-4 py-3.5 sm:px-6">
          <p className="font-mono text-[10px] font-semibold uppercase tracking-[0.16em] text-adx-secondary">
            Centralised Registry
          </p>
          <h2
            id="status-tokens-heading"
            className="mt-0.5 text-base font-bold tracking-tight text-adx-primary"
          >
            Operational Status Registry
          </h2>
        </div>

        <div className="flex flex-wrap gap-3 p-4 sm:p-6">
          {STATUS_KEYS.map((statusKey) => (
            <div
              key={statusKey}
              className="flex items-center gap-2.5 rounded-[3px] border border-adx-border bg-adx-muted/60 px-3 py-2"
            >
              <StatusBadge status={statusKey} size="md" />
              <span className="font-mono text-[11px] text-adx-secondary">
                {STATUS_REGISTRY[statusKey].color}
              </span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
