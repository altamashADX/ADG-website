import type { Metadata } from "next";
import { AdministrationWorkspace } from "@/components/workspaces/AdministrationWorkspace";

export const metadata: Metadata = {
  title: "Administration",
};

export default function AdministrationPage() {
  return <AdministrationWorkspace />;
}
