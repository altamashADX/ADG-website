import type { Metadata } from "next";
import { CommercialWorkspace } from "@/components/workspaces/CommercialWorkspace";

export const metadata: Metadata = {
  title: "Commercial",
};

export default function CommercialPage() {
  return <CommercialWorkspace />;
}
