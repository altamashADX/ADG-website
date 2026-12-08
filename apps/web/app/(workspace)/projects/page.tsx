import type { Metadata } from "next";
import { ProjectsWorkspace } from "@/components/workspaces/ProjectsWorkspace";

export const metadata: Metadata = {
  title: "Projects",
};

export default function ProjectsPage() {
  return <ProjectsWorkspace />;
}
