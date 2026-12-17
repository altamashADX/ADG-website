import type { Metadata } from "next";
import Link from "next/link";
import { ArrowUpRight, MapPin, Phone } from "lucide-react";
import { GoogleMapEmbed } from "@/components/public/GoogleMapEmbed";
import { PageHero } from "@/components/public/PageHero";
import { ProjectPhotoFrame } from "@/components/public/ProjectPhotoFrame";
import { ADG_BUSINESS, EXECUTION_PROCESS, SITE_URL } from "@/lib/adg-data";
import { buildWebPageJsonLd } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Our Studio & Ripon Street Workshop",
  description:
    "Inside AD Graphics & Company's central Kolkata design studio on Muzaffar Ahmed Street and fabrication workshop on Ripon Street.",
  alternates: { canonical: `${SITE_URL}/studio` },
  openGraph: {
    title: "Our Studio & Ripon Street Workshop | ADG Kolkata",
    description:
      "Design planning studio on Muzaffar Ahmed Street and fabrication workshop on Ripon Street, Kolkata.",
    url: `${SITE_URL}/studio`,
  },
};

export default function StudioPage() {
  const jsonLd = buildWebPageJsonLd({
    path: "/studio",
    title: "Our Studio & Workshop — AD Graphics & Company",
    description:
      "Design planning studio and physical fabrication workshop in central Kolkata.",
  });

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow="DUAL-LOCATION KOLKATA OPERATIONS"
        title="OUR STUDIO & FABRICATION FACILITY."
        description="Architectural design, estimation, and shop drawing development operate in tandem with physical fabrication in central Kolkata."
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Our Studio", path: "/studio" },
        ]}
      />

      <section className="bg-[#10100F] text-[#EFEEE9]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10 lg:py-24">
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
            <div className="border border-white/15 bg-[#090909] p-8">
              <div className="flex items-center gap-2 pub-mono text-[10px] uppercase tracking-[0.2em] text-[#D4AF37]">
                <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
                <span>LOCATION 01 · DESIGN &amp; COMMERCIAL OFFICE</span>
              </div>
              <h2 className="mt-3 pub-display text-3xl font-bold">
                47B, Muzaffar Ahmed Street
              </h2>
              <p className="mt-1 pub-mono text-xs text-[#A7A59E]">
                Kolkata – 700016, West Bengal, India
              </p>
              <p className="mt-5 text-sm leading-relaxed text-[#A7A59E]">
                Our studio office handles client discovery briefings, spatial
                planning, elevation concepts, CAD shop drawings, BOQ cost
                engineering, material swatch approvals, and project management
                coordination.
              </p>
              <ProjectPhotoFrame
                src="/images/work/office-interior-wall-branding.webp"
                alt="ADG commercial office interior graphics and reception space"
                width={1400}
                height={784}
                code="STD-47"
                caption="INTERIOR IDENTITY & PLANNING EXECUTION"
                theme="dark"
                className="mt-6"
              />
            </div>

            <div className="border border-white/15 bg-[#090909] p-8">
              <div className="flex items-center gap-2 pub-mono text-[10px] uppercase tracking-[0.2em] text-[#D4AF37]">
                <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
                <span>LOCATION 02 · FABRICATION &amp; MANUFACTURING FACILITY</span>
              </div>
              <h2 className="mt-3 pub-display text-3xl font-bold">
                8A, Ripon Street
              </h2>
              <p className="mt-1 pub-mono text-xs text-[#A7A59E]">
                Kolkata – 700016, West Bengal, India
              </p>
              <p className="mt-5 text-sm leading-relaxed text-[#A7A59E]">
                Our workshop executes CNC jali routing, ACP tray grooving and
                cassette folding, 3D acrylic &amp; stainless steel letter
                fabrication, structural steel sub-frames, custom commercial
                furniture assembly, and pre-dispatch testing.
              </p>
              <ProjectPhotoFrame
                src="/images/work/3d-letter-assembly-workshop.webp"
                alt="Craftsman assembling fabricated 3D acrylic channel letters inside ADG workshop"
                width={1050}
                height={1400}
                code="FAC-8A"
                caption="8A RIPON STREET WORKSHOP · 3D LETTER ASSEMBLY"
                theme="dark"
                className="mt-6"
              />
            </div>
          </div>

          <div className="mt-10">
            <GoogleMapEmbed theme="dark" defaultLocation="factory" />
          </div>
        </div>
      </section>

      <section className="border-t border-[#090909]/10 bg-[#EFEEE9] text-[#090909]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10 lg:py-20">
          <h2 className="pub-display text-3xl font-bold tracking-tight sm:text-4xl">
            End-to-End Studio Workflow
          </h2>
          <div className="mt-8 grid grid-cols-1 gap-4 md:grid-cols-3">
            {EXECUTION_PROCESS.map((item) => (
              <div
                key={item.step}
                className="border border-[#090909]/15 bg-[#FFFFFF] p-6"
              >
                <span className="pub-mono text-xs font-semibold text-[#705717]">
                  {item.step}
                </span>
                <h3 className="mt-2 pub-display text-xl font-bold">
                  {item.title}
                </h3>
                <p className="mt-2 text-sm text-[#4A4943]">{item.summary}</p>
              </div>
            ))}
          </div>

          <div className="mt-10 flex flex-wrap gap-4">
            <Link
              href="/quote"
              className="inline-flex items-center gap-2 bg-[#090909] px-6 py-3.5 pub-mono text-xs font-semibold uppercase tracking-[0.16em] text-[#EFEEE9] hover:bg-[#9B7C2D] hover:text-[#090909]"
            >
              <span>Schedule a Studio Consultation</span>
              <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <a
              href={ADG_BUSINESS.phoneHref}
              className="inline-flex items-center gap-2 border border-[#090909] px-6 py-3.5 pub-mono text-xs font-semibold uppercase tracking-[0.16em] text-[#090909]"
            >
              <Phone className="h-3.5 w-3.5" aria-hidden="true" />
              <span>{ADG_BUSINESS.phoneDisplay}</span>
            </a>
          </div>
        </div>
      </section>
    </>
  );
}
