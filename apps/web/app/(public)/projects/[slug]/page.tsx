import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowUpRight, Check } from "lucide-react";
import { ArchitecturalDiagram } from "@/components/public/ArchitecturalDiagram";
import { PageHero } from "@/components/public/PageHero";
import { ProjectPhotoFrame } from "@/components/public/ProjectPhotoFrame";
import { SocialShareBar } from "@/components/public/SocialShareBar";
import { SITE_URL } from "@/lib/adg-data";
import {
  getProjectBySlug,
  PORTFOLIO_DOSSIERS,
} from "@/lib/projects-and-insights";
import { buildWebPageJsonLd } from "@/lib/seo";
import { getServiceBySlug } from "@/lib/services-catalog";

export async function generateStaticParams() {
  return PORTFOLIO_DOSSIERS.map((p) => ({ slug: p.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const project = getProjectBySlug(slug);
  if (!project) return {};
  const leadPhoto = project.galleryImages[0]?.src ?? "/images/work/manyavar-heritage-led-fascia-kolkata.webp";
  const canonicalUrl = `${SITE_URL}/projects/${project.slug}`;
  return {
    title: project.seoTitle,
    description: project.seoDescription,
    alternates: { canonical: canonicalUrl },
    openGraph: {
      title: project.seoTitle,
      description: project.seoDescription,
      url: canonicalUrl,
      type: "article",
      locale: "en_IN",
      images: [
        {
          url: leadPhoto,
          alt: project.galleryImages[0]?.alt || project.title,
        },
      ],
    },
    twitter: {
      card: "summary_large_image",
      title: project.seoTitle,
      description: project.seoDescription,
      images: [leadPhoto],
    },
  };
}

export default async function ProjectDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const project = getProjectBySlug(slug);
  if (!project) notFound();

  const relatedServices = project.relatedServiceSlugs
    .map((s) => getServiceBySlug(s))
    .filter((s) => s !== undefined);

  const jsonLd = buildWebPageJsonLd({
    path: `/projects/${project.slug}`,
    title: project.title,
    description: project.seoDescription,
  });

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow={`${project.code} · ${project.category}`}
        title={project.title}
        description={project.brief}
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Projects", path: "/projects" },
          { name: project.title, path: `/projects/${project.slug}` },
        ]}
      />

      <section className="bg-[#10100F] text-[#EFEEE9]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10 lg:py-24">
          <div className="grid grid-cols-1 gap-10 lg:grid-cols-12">
            <div className="lg:col-span-7">
              {project.galleryImages[0] ? (
                <ProjectPhotoFrame
                  src={project.galleryImages[0].src}
                  alt={project.galleryImages[0].alt}
                  width={1400}
                  height={960}
                  code={project.code}
                  caption={project.galleryImages[0].caption || project.title}
                  theme="dark"
                  priority
                />
              ) : (
                <ArchitecturalDiagram
                  variant={project.diagramVariant}
                  code={project.code}
                  label="AWAITING APPROVED PROJECT IMAGERY · UPLOAD VIA ADX OS"
                  theme="dark"
                />
              )}

              {project.galleryImages.length > 1 && (
                <div className="mt-6 grid grid-cols-1 gap-6 sm:grid-cols-2">
                  {project.galleryImages.slice(1).map((img, i) => (
                    <ProjectPhotoFrame
                      key={img.src}
                      src={img.src}
                      alt={img.alt}
                      width={1200}
                      height={900}
                      code={`${project.code}-0${i + 2}`}
                      caption={img.caption || project.title}
                      theme="dark"
                    />
                  ))}
                </div>
              )}

              <div className="mt-10 grid grid-cols-1 gap-6 sm:grid-cols-2">
                <div className="border border-white/15 bg-[#090909] p-6">
                  <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                    01 · SITE CHALLENGE
                  </p>
                  <p className="mt-3 text-sm leading-relaxed text-[#A7A59E]">
                    {project.challenge}
                  </p>
                </div>

                <div className="border border-white/15 bg-[#090909] p-6">
                  <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                    02 · ENGINEERED SOLUTION
                  </p>
                  <p className="mt-3 text-sm leading-relaxed text-[#A7A59E]">
                    {project.solution}
                  </p>
                </div>
              </div>
            </div>

            <div className="space-y-6 lg:col-span-5">
              <div className="border border-white/15 bg-[#090909] p-6">
                <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                  DOSSIER METADATA
                </p>
                <dl className="mt-4 space-y-3 text-sm">
                  <div className="flex justify-between gap-4 border-b border-white/10 pb-2">
                    <dt className="text-[#A7A59E]">Category</dt>
                    <dd className="font-medium">{project.category}</dd>
                  </div>
                  <div className="flex justify-between gap-4 border-b border-white/10 pb-2">
                    <dt className="text-[#A7A59E]">Location</dt>
                    <dd className="font-medium">{project.location}</dd>
                  </div>
                  <div className="flex justify-between gap-4 border-b border-white/10 pb-2">
                    <dt className="text-[#A7A59E]">Client Disclosure</dt>
                    <dd className="font-medium">
                      {project.clientApproved && project.clientName
                        ? project.clientName
                        : "Restricted / Template Dossier"}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-4">
                    <dt className="text-[#A7A59E]">Imagery Status</dt>
                    <dd className="pub-mono text-xs text-[#D4AF37]">
                      {project.imageryStatus === "approved"
                        ? "Approved Photography"
                        : "Awaiting Approved Imagery"}
                    </dd>
                  </div>
                </dl>
              </div>

              <div className="border border-white/15 bg-[#090909] p-6">
                <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                  MATERIALS &amp; SYSTEMS
                </p>
                <ul className="mt-4 flex flex-wrap gap-2">
                  {project.materials.map((mat) => (
                    <li
                      key={mat}
                      className="border border-white/15 bg-[#10100F] px-3 py-1.5 pub-mono text-xs text-[#EFEEE9]"
                    >
                      {mat}
                    </li>
                  ))}
                </ul>
              </div>

              <div className="border border-white/15 bg-[#090909] p-6">
                <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                  EXECUTION DETAILS
                </p>
                <ul className="mt-4 space-y-2.5">
                  {project.executionDetails.map((detail) => (
                    <li key={detail} className="flex items-start gap-2.5 text-sm text-[#A7A59E]">
                      <Check className="mt-0.5 h-4 w-4 shrink-0 text-[#D4AF37]" aria-hidden="true" />
                      <span>{detail}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {relatedServices.length > 0 && (
                <div className="border border-white/15 bg-[#090909] p-6">
                  <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                    RELATED SERVICES
                  </p>
                  <ul className="mt-3 space-y-2">
                    {relatedServices.map((srv) => (
                      <li key={srv.slug}>
                        <Link
                          href={`/services/${srv.slug}`}
                          className="inline-flex items-center gap-1.5 text-sm text-[#EFEEE9] hover:text-[#D4AF37]"
                        >
                          <span>{srv.title}</span>
                          <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                        </Link>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <Link
                href="/quote"
                className="inline-flex w-full items-center justify-center gap-2 border border-[#D4AF37] bg-[#D4AF37] px-6 py-4 pub-mono text-xs font-semibold uppercase tracking-[0.18em] text-[#090909] hover:bg-[#EFEEE9]"
              >
                <span>Request Similar Build Quote</span>
                <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
              </Link>

              <SocialShareBar
                url={`${SITE_URL}/projects/${project.slug}`}
                title={`${project.title} — AD Graphics & Company`}
                theme="dark"
                label="SHARE CASE STUDY"
              />
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
