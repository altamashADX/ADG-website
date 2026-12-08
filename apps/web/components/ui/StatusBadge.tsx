import type { CSSProperties } from "react";
import { getStatusDefinition, type OperationalStatus } from "@/lib/statuses";

interface StatusBadgeProps {
  status: OperationalStatus;
  label?: string;
  showDot?: boolean;
  variant?: "inline" | "bordered";
  size?: "sm" | "md";
  className?: string;
}

export function StatusBadge({
  status,
  label,
  showDot = true,
  variant = "inline",
  size = "sm",
  className = "",
}: StatusBadgeProps) {
  const definition = getStatusDefinition(status);
  const style = { "--status-color": definition.color } as CSSProperties;

  if (variant === "bordered" || status === "critical" || status === "overdue") {
    const sizeClass =
      size === "md" ? "px-2 py-1 text-[11px]" : "px-1.5 py-0.5 text-[10px]";

    return (
      <span
        style={style}
        className={`adx-status-tint inline-flex items-center gap-1.5 rounded-[2px] border font-mono font-semibold uppercase tracking-[0.1em] leading-none ${sizeClass} ${className}`}
      >
        {showDot && (
          <span
            className="adx-status-dot h-1.5 w-1.5 shrink-0 rounded-[1px]"
            aria-hidden="true"
          />
        )}
        <span>{label ?? definition.label}</span>
      </span>
    );
  }

  return (
    <span
      style={style}
      className={`inline-flex items-center gap-1.5 font-mono font-medium uppercase tracking-[0.08em] leading-none ${
        size === "md" ? "text-[11px]" : "text-[10px]"
      } ${className}`}
    >
      {showDot && (
        <span
          className="adx-status-dot h-1.5 w-1.5 shrink-0 rounded-[1px]"
          aria-hidden="true"
        />
      )}
      <span className="adx-status-text">{label ?? definition.label}</span>
    </span>
  );
}
