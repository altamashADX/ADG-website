export type OperationalStatus =
  | "success"
  | "in-progress"
  | "pending"
  | "overdue"
  | "on-hold"
  | "draft"
  | "approved"
  | "rejected"
  | "critical";

export interface StatusDefinition {
  id: OperationalStatus;
  label: string;
  color: string;
}

export const STATUS_REGISTRY: Record<OperationalStatus, StatusDefinition> = {
  success: {
    id: "success",
    label: "Success",
    color: "#10B981",
  },
  "in-progress": {
    id: "in-progress",
    label: "In Progress",
    color: "#3B82F6",
  },
  pending: {
    id: "pending",
    label: "Pending",
    color: "#F59E0B",
  },
  overdue: {
    id: "overdue",
    label: "Overdue",
    color: "#EF4444",
  },
  "on-hold": {
    id: "on-hold",
    label: "On Hold",
    color: "#64748B",
  },
  draft: {
    id: "draft",
    label: "Draft",
    color: "#94A3B8",
  },
  approved: {
    id: "approved",
    label: "Approved",
    color: "#16A34A",
  },
  rejected: {
    id: "rejected",
    label: "Rejected",
    color: "#F43F5E",
  },
  critical: {
    id: "critical",
    label: "Critical",
    color: "#B91C1C",
  },
};

export function getStatusDefinition(status: OperationalStatus): StatusDefinition {
  return STATUS_REGISTRY[status];
}
