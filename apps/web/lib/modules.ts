export type ModuleGroupId = "COMMAND" | "BUSINESS" | "INTELLIGENCE" | "SYSTEM";

export type ModuleId =
  | "command-centre"
  | "crm"
  | "commercial"
  | "projects"
  | "procurement"
  | "workforce"
  | "finance"
  | "government-tenders"
  | "documents"
  | "ai-automations"
  | "administration"
  | "settings";

export type ModuleIconName =
  | "layout-dashboard"
  | "users"
  | "briefcase"
  | "folder-kanban"
  | "shopping-cart"
  | "user-check"
  | "landmark"
  | "file-badge"
  | "files"
  | "sparkles"
  | "shield"
  | "settings";

export interface ModuleDefinition {
  id: ModuleId;
  name: string;
  navLabel: string;
  route: string;
  group: ModuleGroupId;
  color: string;
  icon: ModuleIconName;
  description: string;
}

export interface NavigationGroup {
  id: ModuleGroupId;
  label: string;
}

export const NAVIGATION_GROUPS: readonly NavigationGroup[] = [
  { id: "COMMAND", label: "COMMAND" },
  { id: "BUSINESS", label: "BUSINESS" },
  { id: "INTELLIGENCE", label: "INTELLIGENCE" },
  { id: "SYSTEM", label: "SYSTEM" },
] as const;

export const MODULE_REGISTRY: readonly ModuleDefinition[] = [
  {
    id: "command-centre",
    name: "Command Centre",
    navLabel: "Command Centre",
    route: "/os",
    group: "COMMAND",
    color: "#D4AF37",
    icon: "layout-dashboard",
    description:
      "Executive overview across operations, active delivery, commercial pipeline, and financial status.",
  },
  {
    id: "crm",
    name: "CRM & Clients",
    navLabel: "CRM & Clients",
    route: "/os/crm",
    group: "BUSINESS",
    color: "#3B82F6",
    icon: "users",
    description:
      "Client accounts, incoming enquiries, relationship history, and stakeholder contacts.",
  },
  {
    id: "commercial",
    name: "Commercial",
    navLabel: "Commercial",
    route: "/os/commercial",
    group: "BUSINESS",
    color: "#8B5CF6",
    icon: "briefcase",
    description:
      "Quotations, proposals, pricing schedules, and contract commercial terms.",
  },
  {
    id: "projects",
    name: "Projects",
    navLabel: "Projects",
    route: "/os/projects",
    group: "BUSINESS",
    color: "#06B6D4",
    icon: "folder-kanban",
    description:
      "Active project delivery, milestones, production schedules, and execution health.",
  },
  {
    id: "procurement",
    name: "Procurement",
    navLabel: "Procurement",
    route: "/os/procurement",
    group: "BUSINESS",
    color: "#F59E0B",
    icon: "shopping-cart",
    description:
      "Supplier orders, material requisitions, vendor lead times, and purchase approvals.",
  },
  {
    id: "workforce",
    name: "Workforce",
    navLabel: "Workforce",
    route: "/os/workforce",
    group: "BUSINESS",
    color: "#EC4899",
    icon: "user-check",
    description:
      "Team capacity, crew allocation, attendance tracking, and departmental roles.",
  },
  {
    id: "finance",
    name: "Finance",
    navLabel: "Finance",
    route: "/os/finance",
    group: "BUSINESS",
    color: "#10B981",
    icon: "landmark",
    description:
      "Receivables, invoicing, payables, cash-flow tracking, and ledger reconciliation.",
  },
  {
    id: "government-tenders",
    name: "Government Tenders",
    navLabel: "Government Tenders",
    route: "/os/tenders",
    group: "INTELLIGENCE",
    color: "#6366F1",
    icon: "file-badge",
    description:
      "Public procurement bids, compliance checklists, tender deadlines, and submission tracking.",
  },
  {
    id: "documents",
    name: "Documents",
    navLabel: "Documents",
    route: "/os/documents",
    group: "INTELLIGENCE",
    color: "#94A3B8",
    icon: "files",
    description:
      "Controlled company documentation, technical drawings, contracts, and policy records.",
  },
  {
    id: "ai-automations",
    name: "AI & Automations",
    navLabel: "AI & Automations",
    route: "/os/ai-automations",
    group: "INTELLIGENCE",
    color: "#A855F7",
    icon: "sparkles",
    description:
      "Automated workflows, document intelligence, operational alerts, and system triggers.",
  },
  {
    id: "administration",
    name: "Administration",
    navLabel: "Administration",
    route: "/os/administration",
    group: "SYSTEM",
    color: "#64748B",
    icon: "shield",
    description:
      "Organisation structure, access policies, audit trails, and workspace governance.",
  },
  {
    id: "settings",
    name: "Settings",
    navLabel: "Settings",
    route: "/os/settings",
    group: "SYSTEM",
    color: "#64748B",
    icon: "settings",
    description:
      "Appearance preferences, regional defaults, notification controls, and system diagnostics.",
  },
] as const;

const MODULE_BY_ID: Record<ModuleId, ModuleDefinition> = MODULE_REGISTRY.reduce(
  (acc, item) => {
    acc[item.id] = item;
    return acc;
  },
  {} as Record<ModuleId, ModuleDefinition>,
);

export function getModuleById(id: ModuleId): ModuleDefinition {
  return MODULE_BY_ID[id];
}

export function getModuleByRoute(pathname: string): ModuleDefinition {
  const exact = MODULE_REGISTRY.find((mod) => mod.route === pathname);
  if (exact) return exact;

  const prefixMatch = MODULE_REGISTRY.find(
    (mod) => mod.route !== "/os" && pathname.startsWith(`${mod.route}/`),
  );
  return prefixMatch ?? MODULE_BY_ID["command-centre"];
}

export function getModulesByGroup(group: ModuleGroupId): ModuleDefinition[] {
  return MODULE_REGISTRY.filter((mod) => mod.group === group);
}
