import type { Metadata } from "next";
import { FinanceWorkspace } from "@/components/workspaces/FinanceWorkspace";

export const metadata: Metadata = {
  title: "Finance",
};

export default function FinancePage() {
  return <FinanceWorkspace />;
}
