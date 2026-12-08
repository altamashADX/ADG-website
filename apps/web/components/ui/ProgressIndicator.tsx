import type { CSSProperties } from "react";
import { getModuleById, type ModuleId } from "@/lib/modules";
import { getStatusDefinition, type OperationalStatus } from "@/lib/statuses";

interface ProgressIndicatorProps {
  value: number;
  max?: number;
  label?: string;
  moduleId?: ModuleId;
  status?: OperationalStatus;
  showValue?: boolean;
  size?: "sm" | "md";
  className?: string;
}

export function ProgressIndicator({
  value,
  max = 100,
  label,
  moduleId,
  status,
  showValue = false,
  size = "sm",
  className = "",
}: ProgressIndicatorProps) {
  const safeMax = max > 0 ? max : 100;
  const clamped = Math.min(Math.max(value, 0), safeMax);
  const percent = Math.round((clamped / safeMax) * 100);

  const color = status
    ? getStatusDefinition(status).color
    : moduleId
      ? getModuleById(moduleId).color
      : "var(--adx-accent)";

  const barStyle = {
    width: `${percent}%`,
    backgroundColor: color,
  } as CSSProperties;

  const trackHeight = size === "md" ? "h-1.5" : "h-1";

  return (
    <div className={`w-full ${className}`}>
      {(label || showValue) && (
        <div className="mb-1 flex items-center justify-between gap-2 text-[11px]">
          {label ? (
            <span className="truncate text-adx-secondary">{label}</span>
          ) : (
            <span />
          )}
          {showValue && (
            <span className="font-mono font-medium tabular-nums text-adx-primary">
              {percent}%
            </span>
          )}
        </div>
      )}
      <div
        role="progressbar"
        aria-label={label ?? "Progress"}
        aria-valuemin={0}
        aria-valuemax={safeMax}
        aria-valuenow={clamped}
        className={`w-full overflow-hidden rounded-[1px] bg-adx-muted ${trackHeight}`}
      >
        <div
          style={barStyle}
          className="h-full transition-[width] duration-200"
        />
      </div>
    </div>
  );
}

export interface ProgressSegment {
  id: string;
  label: string;
  percentage: number;
  status?: OperationalStatus;
  color?: string;
}

interface SegmentedProgressProps {
  segments: readonly ProgressSegment[];
  ariaLabel?: string;
}

export function SegmentedProgress({
  segments,
  ariaLabel = "Status distribution",
}: SegmentedProgressProps) {
  return (
    <div
      role="img"
      aria-label={ariaLabel}
      className="flex h-2 w-full overflow-hidden rounded-[2px] border border-adx-border bg-adx-muted"
    >
      {segments.map((segment) => {
        const bgColor =
          segment.color ??
          (segment.status
            ? getStatusDefinition(segment.status).color
            : "var(--adx-accent)");
        return (
          <div
            key={segment.id}
            title={`${segment.label}: ${segment.percentage}%`}
            style={{
              width: `${Math.max(0, segment.percentage)}%`,
              backgroundColor: bgColor,
            }}
            className="h-full border-r border-adx-bg last:border-r-0 transition-[width] duration-200"
          />
        );
      })}
    </div>
  );
}

interface TimelineBarProps {
  stages: readonly string[];
  activeStageIndex: number;
  moduleId: ModuleId;
  status: OperationalStatus;
}

export function TimelineBar({
  stages,
  activeStageIndex,
  moduleId,
  status,
}: TimelineBarProps) {
  const color =
    status === "on-hold" || status === "overdue"
      ? getStatusDefinition(status).color
      : getModuleById(moduleId).color;

  return (
    <div
      role="img"
      aria-label={`Stage ${activeStageIndex} of ${stages.length}: ${
        stages[activeStageIndex - 1] ?? ""
      }`}
      className="flex items-center gap-1"
    >
      {stages.map((stage, idx) => {
        const step = idx + 1;
        const completed = step <= activeStageIndex;
        return (
          <span
            key={stage}
            title={stage}
            style={completed ? { backgroundColor: color } : undefined}
            className={`h-1.5 flex-1 rounded-[1px] ${
              completed ? "" : "bg-adx-muted border border-adx-border"
            }`}
          />
        );
      })}
    </div>
  );
}
