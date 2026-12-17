import type { Metadata } from "next";
import { DocumentsWorkspace } from "@/components/workspaces/DocumentsWorkspace";

export const metadata: Metadata = {
  title: "Documents",
};

export default function DocumentsPage() {
  return <DocumentsWorkspace />;
}
