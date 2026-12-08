import type { Metadata } from "next";
import { TendersWorkspace } from "@/components/workspaces/TendersWorkspace";

export const metadata: Metadata = {
  title: "Government Tenders",
};

export default function TendersPage() {
  return <TendersWorkspace />;
}
