import type { Metadata } from "next";
import { PageHero } from "@/components/public/PageHero";
import { ProjectsFilterClient } from "@/components/public/ProjectsFilterClient";
import { SITE_URL } from "@/lib/adg-data";
import { PORTFOLIO_DOSSIERS } from "@/lib/projects-and-insights";
import { buildWebPageJsonLd } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Selected Projects & Build Dossiers",
  description:
    "Explore AD Graphics & Company's technical build dossiers across Commercial Interiors, LED & 3D Signage, ACP Facades, and CNC Jali Fabrication in Kolkata.",
  alternates: { canonical: `${SITE_URL}/projects` },
  openGraph: {
    title: "Selected Projects & Build Dossiers | ADG Kolkata",
    description:
      "Completed projects and build dossiers across signage, interiors, and fabrication in Kolkata.",
    url: `${SITE_URL}/projects`,
  },
};

export default function ProjectsPage() {
  const jsonLd = buildWebPageJsonLd({
    path: "/projects",
    title: "Selected Projects & Build Dossiers — AD Graphics & Company",
    description:
      "Architectural and fabrication execution dossiers across ADG's three strategic pillars.",
  });

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow="SELECTED WORK · DOSSIER ARCHIVE"
        title="PROJECT & EXECUTION DOSSIERS."
        description="Structured case-study templates documenting challenge, engineering solution, material stack, and site execution. Approved site photography is published as client releases are confirmed."
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Selected Projects", path: "/projects" },
        ]}
      />

      <section className="bg-[#10100F] text-[#EFEEE9]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10 lg:py-24">
          <ProjectsFilterClient projects={PORTFOLIO_DOSSIERS} />
        </div>
      </section>
    </>
  );
}
