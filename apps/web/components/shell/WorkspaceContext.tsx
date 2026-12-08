"use client";

import {
  createContext,
  Suspense,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  useSyncExternalStore,
  type ReactNode,
} from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { getModuleByRoute, type ModuleId } from "@/lib/modules";
import type { OperationalStatus } from "@/lib/statuses";
import { SIDEBAR_STORAGE_KEY, type WorkspaceViewState } from "@/lib/theme";

export interface InspectorMetadataField {
  label: string;
  value: string;
  mono?: boolean;
}

export interface InspectorSection {
  heading: string;
  fields: readonly InspectorMetadataField[];
}

export interface InspectorFutureAction {
  id: string;
  label: string;
  reason?: string;
}

export interface InspectorRecord {
  id: string;
  code: string;
  title: string;
  subtitle?: string;
  moduleId: ModuleId;
  status: OperationalStatus;
  isDemo?: boolean;
  targetHref?: string;
  targetLabel?: string;
  sections: readonly InspectorSection[];
  notes?: readonly string[];
  futureActions?: readonly InspectorFutureAction[];
}

export interface BackContext {
  href: string;
  label: string;
}

interface WorkspaceContextValue {
  viewState: WorkspaceViewState;
  setViewState: (state: WorkspaceViewState) => void;
  commandPaletteOpen: boolean;
  openCommandPalette: () => void;
  closeCommandPalette: () => void;
  toggleCommandPalette: () => void;
  sidebarCollapsed: boolean;
  toggleSidebarCollapsed: () => void;
  mobileNavOpen: boolean;
  setMobileNavOpen: (open: boolean) => void;
  inspectorRecord: InspectorRecord | null;
  openInspector: (record: InspectorRecord) => void;
  closeInspector: () => void;
  inspectParam: string | null;
  backContext: BackContext | null;
  navigateWithRecord: (record: InspectorRecord) => void;
}

const SIDEBAR_CHANGE_EVENT = "adx-sidebar-change";

const WorkspaceContext = createContext<WorkspaceContextValue | undefined>(
  undefined,
);

function readSidebarSnapshot(): boolean {
  if (typeof window === "undefined") return false;
  try {
    return window.localStorage.getItem(SIDEBAR_STORAGE_KEY) === "true";
  } catch {
    return false;
  }
}

function subscribeSidebar(onStoreChange: () => void): () => void {
  if (typeof window === "undefined") return () => {};
  window.addEventListener(SIDEBAR_CHANGE_EVENT, onStoreChange);
  return () => window.removeEventListener(SIDEBAR_CHANGE_EVENT, onStoreChange);
}

function SearchParamsBridge({
  onSync,
}: {
  onSync: (inspect: string | null, from: string | null) => void;
}) {
  const searchParams = useSearchParams();
  const inspect = searchParams.get("inspect");
  const from = searchParams.get("from");

  useEffect(() => {
    onSync(inspect, from);
  }, [from, inspect, onSync]);

  return null;
}

function isEditableTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  const tag = target.tagName.toLowerCase();
  return (
    tag === "input" ||
    tag === "textarea" ||
    tag === "select" ||
    target.isContentEditable
  );
}

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();

  const [viewState, setViewState] = useState<WorkspaceViewState>("demo");
  const [commandPaletteOpen, setCommandPaletteOpen] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [inspectorRecord, setInspectorRecord] =
    useState<InspectorRecord | null>(null);
  const [inspectParam, setInspectParam] = useState<string | null>(null);
  const [fromParam, setFromParam] = useState<string | null>(null);

  const sidebarCollapsed = useSyncExternalStore(
    subscribeSidebar,
    readSidebarSnapshot,
    () => false,
  );

  const toggleSidebarCollapsed = useCallback(() => {
    const next = !readSidebarSnapshot();
    try {
      window.localStorage.setItem(SIDEBAR_STORAGE_KEY, String(next));
    } catch {
      // Ignore storage errors
    }
    window.dispatchEvent(new Event(SIDEBAR_CHANGE_EVENT));
  }, []);

  const syncSearchParams = useCallback(
    (inspect: string | null, from: string | null) => {
      setInspectParam(inspect);
      setFromParam(from);
    },
    [],
  );

  const openCommandPalette = useCallback(() => setCommandPaletteOpen(true), []);
  const closeCommandPalette = useCallback(() => setCommandPaletteOpen(false), []);
  const toggleCommandPalette = useCallback(
    () => setCommandPaletteOpen((prev) => !prev),
    [],
  );

  const openInspector = useCallback((record: InspectorRecord) => {
    setInspectorRecord(record);
  }, []);

  const closeInspector = useCallback(() => {
    setInspectorRecord(null);
  }, []);

  const navigateWithRecord = useCallback(
    (record: InspectorRecord) => {
      if (!record.targetHref) return;
      const separator = record.targetHref.includes("?") ? "&" : "?";
      const destination = `${record.targetHref}${separator}inspect=${encodeURIComponent(
        record.code,
      )}&from=${encodeURIComponent(pathname)}`;
      setInspectorRecord(null);
      router.push(destination);
    },
    [pathname, router],
  );

  const backContext = useMemo<BackContext | null>(() => {
    if (!fromParam || fromParam === pathname) return null;
    const originModule = getModuleByRoute(fromParam);
    return {
      href: fromParam,
      label: originModule.name,
    };
  }, [fromParam, pathname]);

  // Global keyboard shortcuts: Ctrl/Cmd+K, [, Escape
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setCommandPaletteOpen((prev) => !prev);
        return;
      }

      if (event.key === "Escape") {
        if (commandPaletteOpen) {
          event.preventDefault();
          setCommandPaletteOpen(false);
          return;
        }
        if (inspectorRecord) {
          event.preventDefault();
          setInspectorRecord(null);
          return;
        }
        if (mobileNavOpen) {
          event.preventDefault();
          setMobileNavOpen(false);
        }
        return;
      }

      if (event.key === "[" && !event.ctrlKey && !event.metaKey && !event.altKey) {
        if (isEditableTarget(event.target) || commandPaletteOpen) return;
        event.preventDefault();
        toggleSidebarCollapsed();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [
    commandPaletteOpen,
    inspectorRecord,
    mobileNavOpen,
    toggleSidebarCollapsed,
  ]);

  const value = useMemo<WorkspaceContextValue>(
    () => ({
      viewState,
      setViewState,
      commandPaletteOpen,
      openCommandPalette,
      closeCommandPalette,
      toggleCommandPalette,
      sidebarCollapsed,
      toggleSidebarCollapsed,
      mobileNavOpen,
      setMobileNavOpen,
      inspectorRecord,
      openInspector,
      closeInspector,
      inspectParam,
      backContext,
      navigateWithRecord,
    }),
    [
      backContext,
      closeCommandPalette,
      closeInspector,
      commandPaletteOpen,
      inspectParam,
      inspectorRecord,
      mobileNavOpen,
      navigateWithRecord,
      openCommandPalette,
      openInspector,
      sidebarCollapsed,
      toggleCommandPalette,
      toggleSidebarCollapsed,
      viewState,
    ],
  );

  return (
    <WorkspaceContext.Provider value={value}>
      <Suspense fallback={null}>
        <SearchParamsBridge onSync={syncSearchParams} />
      </Suspense>
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace(): WorkspaceContextValue {
  const context = useContext(WorkspaceContext);
  if (!context) {
    throw new Error("useWorkspace must be used within a WorkspaceProvider");
  }
  return context;
}
