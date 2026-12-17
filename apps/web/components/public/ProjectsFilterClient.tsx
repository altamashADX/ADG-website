"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { ArchitecturalDiagram } from "@/components/public/ArchitecturalDiagram";
import { ProjectPhotoFrame } from "@/components/public/ProjectPhotoFrame";
import type { ProjectDossier } from "@/lib/projects-and-insights";

const FILTERS = [
  { id: "all", label: "All Pillars" },
  { id: "spaces-interiors", label: "Spaces & Interiors" },
  { id: "signage-branding", label: "Signage & Branding" },
  { id: "fabrication-engineering", label: "Fabrication & Engineering" },
] as const;

export function ProjectsFilterClient({
  projects,
}: {
  projects: readonly ProjectDossier[];
}) {
  const [active, setActive] = useState<string>("all");

  const filtered =
    active === "all"
      ? projects
      : projects.filter((p) => p.pillar === active);

  return (
    <div>
      <div
        className="flex flex-wrap gap-2 border-b border-white/15 pb-6"
        role="tablist"
        aria-label="Filter projects by pillar"
      >
        {FILTERS.map((f) => {
          const selected = active === f.id;
          return (
            <button
              key={f.id}
              type="button"
              role="tab"
              aria-selected={selected}
              onClick={() => setActive(f.id)}
              className={`border px-4 py-2 pub-mono text-[11px] uppercase tracking-[0.16em] transition-colors ${
                selected
                  ? "border-[#D4AF37] bg-[#D4AF37] text-[#090909]"
                  : "border-white/20 bg-[#090909] text-[#EFEEE9] hover:border-[#D4AF37]"
              }`}
            >
              {f.label}
            </button>
          );
        })}
      </div>

      <div className="mt-10 grid grid-cols-1 gap-6 lg:grid-cols-2">
        {filtered.map((project) => {
          const heroPhoto = project.galleryImages[0];
          return (
            <article
              key={project.slug}
              className="group flex flex-col justify-between border border-white/15 bg-[#090909] p-6 transition-colors hover:border-[#D4AF37]/60"
            >
              <div>
                {heroPhoto ? (
                  <ProjectPhotoFrame
                    src={heroPhoto.src}
                    alt={heroPhoto.alt}
                    width={1400}
                    height={960}
                    code={project.code}
                    caption={heroPhoto.caption || project.category}
                    theme="dark"
                  />
                ) : (
                  <ArchitecturalDiagram
                    variant={project.diagramVariant}
                    code={project.code}
                    label="AWAITING APPROVED PROJECT IMAGERY"
                    theme="dark"
                  />
                )}

                <div className="mt-5 flex flex-wrap items-center justify-between gap-2">
                  <span className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                    {project.category}
                  </span>
                  <span className="pub-mono text-[10px] uppercase tracking-[0.14em] text-[#A7A59E]">
                    {project.location}
                  </span>
                </div>

                <h2 className="mt-2.5 pub-display text-2xl font-bold text-[#EFEEE9]">
                  <Link
                    href={`/projects/${project.slug}`}
                    className="hover:text-[#D4AF37]"
                  >
                    {project.title}
                  </Link>
                </h2>

                <p className="mt-2.5 text-sm leading-relaxed text-[#A7A59E]">
                  {project.brief}
                </p>
              </div>

              <div className="mt-6 border-t border-white/10 pt-4">
                <div className="flex flex-wrap gap-1.5">
                  {project.materials.map((mat) => (
                    <span
                      key={mat}
                      className="border border-white/15 bg-[#10100F] px-2.5 py-1 pub-mono text-[10px] text-[#EFEEE9]/85"
                    >
                      {mat}
                    </span>
                  ))}
                </div>

                <Link
                  href={`/projects/${project.slug}`}
                  className="mt-4 inline-flex items-center gap-2 pub-mono text-[11px] uppercase tracking-[0.16em] text-[#D4AF37] hover:underline"
                >
                  <span>Open Project Dossier</span>
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}
