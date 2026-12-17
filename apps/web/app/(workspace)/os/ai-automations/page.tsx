import type { Metadata } from "next";
import { AiAutomationsWorkspace } from "@/components/workspaces/AiAutomationsWorkspace";

export const metadata: Metadata = {
  title: "AI & Automations",
};

export default function AiAutomationsPage() {
  return <AiAutomationsWorkspace />;
}
