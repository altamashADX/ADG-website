import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { PageHero } from "@/components/public/PageHero";
import { SITE_URL } from "@/lib/adg-data";
import { TECHNICAL_INSIGHTS } from "@/lib/projects-and-insights";
import { buildWebPageJsonLd } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Technical Insights & Buyer Guides",
  description:
    "Engineering-led buyer guides on LED signage types, acrylic vs stainless steel 3D letters, ACP facade cladding, CNC jali thickness, and quotation checklists.",
  alternates: { canonical: `${SITE_URL}/insights` },
  openGraph: {
    title: "Technical Insights & Buyer Guides | ADG Kolkata",
    description:
      "Engineering-led buyer guides on signage substrates, CNC jali cutting, and commercial interior execution.",
    url: `${SITE_URL}/insights`,
  },
};

export default function InsightsPage() {
  const jsonLd = buildWebPageJsonLd({
    path: "/insights",
    title: "Technical Insights & Buyer Guides — AD Graphics & Company",
    description:
      "Material engineering and procurement guides for signage, fabrication, and commercial interiors in Kolkata.",
  });

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow="RESOURCES & TECHNICAL GUIDES"
        title="SPECIFICATION KNOWLEDGE BASE."
        description="Practical, engineering-grounded guides built to help business owners, retail teams, and architects compare signage substrates, jali materials, and interior execution scopes accurately."
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Insights", path: "/insights" },
        ]}
      />

      <section className="bg-[#EFEEE9] text-[#090909]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10 lg:py-24">
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
            {TECHNICAL_INSIGHTS.map((article) => (
              <article
                key={article.slug}
                className="flex flex-col justify-between border border-[#090909]/15 bg-[#FFFFFF] p-7 transition-colors hover:border-[#090909]"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 pub-mono text-[10px] uppercase tracking-[0.16em] text-[#705717]">
                    <span>{article.category}</span>
                    <span>{article.readingTimeMinutes} MIN READ</span>
                  </div>

                  <h2 className="mt-3 pub-display text-2xl font-bold leading-snug tracking-tight">
                    <Link
                      href={`/insights/${article.slug}`}
                      className="hover:text-[#705717]"
                    >
                      {article.title}
                    </Link>
                  </h2>

                  <p className="mt-3 text-sm leading-relaxed text-[#4A4943]">
                    {article.excerpt}
                  </p>
                </div>

                <Link
                  href={`/insights/${article.slug}`}
                  className="mt-6 inline-flex items-center gap-2 border-t border-[#090909]/10 pt-4 pub-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-[#090909] hover:text-[#705717]"
                >
                  <span>Read Technical Guide</span>
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              </article>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
