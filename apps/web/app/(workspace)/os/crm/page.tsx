import type { Metadata } from "next";
import { CrmWorkspace } from "@/components/workspaces/CrmWorkspace";

export const metadata: Metadata = {
  title: "CRM & Clients",
};

export default function CrmPage() {
  return <CrmWorkspace />;
}
