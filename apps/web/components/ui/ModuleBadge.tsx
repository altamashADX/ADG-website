import type { CSSProperties } from "react";
import { getModuleById, type ModuleId } from "@/lib/modules";
import { ModuleIcon } from "./ModuleIcon";

interface ModuleBadgeProps {
  moduleId: ModuleId;
  label?: string;
  showIcon?: boolean;
  minimal?: boolean;
  className?: string;
}

export function ModuleBadge({
  moduleId,
  label,
  showIcon = false,
  minimal = false,
  className = "",
}: ModuleBadgeProps) {
  const mod = getModuleById(moduleId);
  const style = { "--module-color": mod.color } as CSSProperties;

  if (minimal) {
    return (
      <span
        style={style}
        className={`inline-flex items-center gap-1.5 font-mono text-[10px] font-medium uppercase tracking-[0.12em] text-adx-secondary ${className}`}
      >
        <span
          className="adx-module-indicator h-1.5 w-1.5 shrink-0 rounded-[1px]"
          aria-hidden="true"
        />
        <span>{label ?? mod.name}</span>
      </span>
    );
  }

  return (
    <span
      style={style}
      className={`adx-module-tag inline-flex items-center gap-1.5 rounded-[2px] border px-1.5 py-0.5 font-mono text-[10px] font-medium uppercase tracking-[0.08em] ${className}`}
    >
      {showIcon ? (
        <ModuleIcon moduleId={moduleId} size="sm" variant="plain" className="h-3 w-3" />
      ) : (
        <span
          className="adx-module-indicator h-1.5 w-1.5 shrink-0 rounded-[1px]"
          aria-hidden="true"
        />
      )}
      <span>{label ?? mod.name}</span>
    </span>
  );
}
