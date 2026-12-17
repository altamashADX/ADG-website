import type { Metadata } from "next";
import { ProcurementWorkspace } from "@/components/workspaces/ProcurementWorkspace";

export const metadata: Metadata = {
  title: "Procurement",
};

export default function ProcurementPage() {
  return <ProcurementWorkspace />;
}
