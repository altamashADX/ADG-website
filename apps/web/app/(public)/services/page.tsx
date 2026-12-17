import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { PageHero } from "@/components/public/PageHero";
import { BUSINESS_PILLARS, SITE_URL } from "@/lib/adg-data";
import { buildWebPageJsonLd } from "@/lib/seo";
import { getServicesByPillar } from "@/lib/services-catalog";

export const metadata: Metadata = {
  title: "Signage, Fabrication & Interior Services",
  description:
    "Browse all 10 specialised design, signage, workshop fabrication, and commercial interior execution services offered by AD Graphics & Company in Kolkata.",
  alternates: { canonical: `${SITE_URL}/services` },
  openGraph: {
    title: "Signage, Fabrication & Interior Services | ADG Kolkata",
    description:
      "10 specialised design, signage, workshop fabrication, and commercial interior execution services in Kolkata.",
    url: `${SITE_URL}/services`,
  },
};

export default function ServicesIndexPage() {
  const jsonLd = buildWebPageJsonLd({
    path: "/services",
    title: "Services — AD Graphics & Company, Kolkata",
    description:
      "Dedicated design, signage, fabrication, and commercial interior execution services in Kolkata.",
  });

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow="SPECIALISED SERVICE CATALOGUE"
        title="TEN FOCUSED EXECUTION SERVICES."
        description="Explore technical specifications, material comparison tables, quotation checklists, and execution workflows for each core ADG service."
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Services", path: "/services" },
        ]}
      />

      <section className="bg-[#EFEEE9] text-[#090909]">
        <div className="mx-auto max-w-[1440px] space-y-14 px-4 py-16 sm:px-6 lg:px-10 lg:py-24">
          {BUSINESS_PILLARS.map((pillar) => {
            const pillarServices = getServicesByPillar(pillar.id);
            return (
              <div key={pillar.id}>
                <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#090909]/15 pb-4">
                  <h2 className="pub-display text-3xl font-bold">
                    {pillar.index} · {pillar.title}
                  </h2>
                  <span className="pub-mono text-xs text-[#705717]">
                    {pillarServices.length} Dedicated Services
                  </span>
                </div>

                <div className="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2">
                  {pillarServices.map((srv) => (
                    <article
                      key={srv.slug}
                      className="flex flex-col justify-between border border-[#090909]/15 bg-[#FFFFFF] p-7 transition-colors hover:border-[#090909]"
                    >
                      <div>
                        <span className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#705717]">
                          {srv.code}
                        </span>
                        <h3 className="mt-2 pub-display text-2xl font-bold">
                          <Link
                            href={`/services/${srv.slug}`}
                            className="hover:text-[#705717]"
                          >
                            {srv.title}
                          </Link>
                        </h3>
                        <p className="mt-2.5 text-sm leading-relaxed text-[#4A4943]">
                          {srv.summary}
                        </p>
                      </div>

                      <Link
                        href={`/services/${srv.slug}`}
                        className="mt-6 inline-flex items-center gap-2 pub-mono text-xs font-semibold uppercase tracking-[0.15em] text-[#090909] hover:text-[#705717]"
                      >
                        <span>View Specs &amp; Request Quote</span>
                        <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </Link>
                    </article>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      </section>
    </>
  );
}
