import type { Metadata } from "next";
import { WorkforceWorkspace } from "@/components/workspaces/WorkforceWorkspace";

export const metadata: Metadata = {
  title: "Workforce",
};

export default function WorkforcePage() {
  return <WorkforceWorkspace />;
}
