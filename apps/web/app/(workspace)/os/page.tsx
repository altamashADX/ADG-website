import type { Metadata } from "next";
import { CommandCentreView } from "@/components/dashboard/CommandCentreView";

export const metadata: Metadata = {
  title: "Command Centre",
};

export default function CommandCentrePage() {
  return <CommandCentreView />;
}
