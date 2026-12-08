"use client";

import { Moon, Sun } from "lucide-react";
import { useTheme } from "./ThemeProvider";

interface ThemeSwitcherProps {
  compact?: boolean;
}

export function ThemeSwitcher({ compact = false }: ThemeSwitcherProps) {
  const { theme, toggleTheme, mounted } = useTheme();
  const isDark = theme === "dark";

  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={
        mounted
          ? `Switch to ${isDark ? "light" : "dark"} mode`
          : "Toggle colour theme"
      }
      title={
        mounted
          ? `Current: ${isDark ? "Dark" : "Light"} mode — switch theme`
          : "Toggle colour theme"
      }
      className="inline-flex h-8 items-center gap-2 rounded-[4px] border border-adx-border bg-adx-muted px-2.5 text-[11px] font-medium tracking-wider text-adx-primary uppercase transition-colors hover:border-adx-gold/50 hover:bg-adx-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-adx-gold"
    >
      {mounted ? (
        isDark ? (
          <Moon className="h-3.5 w-3.5 text-adx-gold" aria-hidden="true" />
        ) : (
          <Sun className="h-3.5 w-3.5 text-adx-gold" aria-hidden="true" />
        )
      ) : (
        <Moon className="h-3.5 w-3.5 text-adx-secondary" aria-hidden="true" />
      )}
      {!compact && (
        <span className="hidden font-mono sm:inline">
          {mounted ? (isDark ? "Dark" : "Light") : "Theme"}
        </span>
      )}
    </button>
  );
}
