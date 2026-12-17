import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, Check } from "lucide-react";
import { PageHero } from "@/components/public/PageHero";
import { BUSINESS_PILLARS, SITE_URL } from "@/lib/adg-data";
import { buildWebPageJsonLd } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Capabilities | Spaces, Signage & Fabrication",
  description:
    "Explore AD Graphics & Company's complete capabilities across Commercial Interiors, LED & 3D Signage, ACP Cladding, CNC Jali Cutting, and Metal Fabrication in Kolkata.",
  alternates: { canonical: `${SITE_URL}/capabilities` },
  openGraph: {
    title: "Capabilities | Spaces, Signage & Fabrication — ADG Kolkata",
    description:
      "Complete capabilities across Spaces & Interiors, Signage & Branding, and Fabrication & Engineering.",
    url: `${SITE_URL}/capabilities`,
  },
};

export default function CapabilitiesPage() {
  const jsonLd = buildWebPageJsonLd({
    path: "/capabilities",
    title: "ADG Capabilities Matrix",
    description:
      "Three business pillars: Spaces & Interiors, Signage & Branding, and Fabrication & Engineering.",
  });

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow="CAPABILITIES MATRIX"
        title="THREE PILLARS. ONE INTEGRATED BUILD."
        description="Every service ADG delivers falls within three tightly coordinated disciplines—allowing commercial clients to execute spaces, branding, and custom structures without fragmented vendors."
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Capabilities", path: "/capabilities" },
        ]}
      />

      <section className="bg-[#EFEEE9] text-[#090909]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10 lg:py-24 space-y-10">
          {BUSINESS_PILLARS.map((pillar) => (
            <div
              key={pillar.id}
              className="pub-notch border border-[#090909]/15 bg-[#FFFFFF] p-7 sm:p-10"
            >
              <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
                <div className="lg:col-span-5">
                  <span className="pub-mono text-xs font-semibold tracking-[0.18em] text-[#705717]">
                    PILLAR {pillar.index}
                  </span>
                  <h2 className="mt-2 pub-display text-3xl font-bold sm:text-4xl">
                    {pillar.title}
                  </h2>
                  <p className="mt-3 text-sm leading-relaxed text-[#4A4943]">
                    {pillar.description}
                  </p>
                </div>

                <div className="lg:col-span-4">
                  <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#705717]">
                    Core Deliverables
                  </p>
                  <ul className="mt-4 space-y-2">
                    {pillar.capabilities.map((cap) => (
                      <li key={cap} className="flex items-center gap-2 text-sm font-medium">
                        <Check className="h-4 w-4 text-[#705717]" aria-hidden="true" />
                        <span>{cap}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="lg:col-span-3">
                  <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#705717]">
                    Dedicated Service Pages
                  </p>
                  <ul className="mt-4 space-y-2.5">
                    {pillar.relatedServices.map((srv) => (
                      <li key={srv.slug}>
                        <Link
                          href={`/services/${srv.slug}`}
                          className="group inline-flex items-center gap-1.5 text-sm font-semibold text-[#090909] hover:text-[#705717]"
                        >
                          <span>{srv.label}</span>
                          <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
                        </Link>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>
    </>
  );
}
