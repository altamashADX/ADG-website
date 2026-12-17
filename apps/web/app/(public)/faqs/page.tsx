import type { Metadata } from "next";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { PageHero } from "@/components/public/PageHero";
import { SITE_URL } from "@/lib/adg-data";
import { MASTER_FAQS } from "@/lib/projects-and-insights";
import { buildFaqJsonLd, buildWebPageJsonLd } from "@/lib/seo";

export const metadata: Metadata = {
  title: "FAQs | Signage, Fabrication & Interiors",
  description:
    "Answers to common buyer questions about LED signage, 3D letters, ACP cladding, CNC jali cutting, site surveys, BOQ pricing factors, and commercial interiors in Kolkata.",
  alternates: { canonical: `${SITE_URL}/faqs` },
  openGraph: {
    title: "Frequently Asked Questions | AD Graphics & Company Kolkata",
    description:
      "Clear answers on site surveys, substrates, workshop fabrication, and quotations in Kolkata.",
    url: `${SITE_URL}/faqs`,
  },
};

export default function FaqsPage() {
  const allFaqs = MASTER_FAQS.flatMap((group) => group.items);
  const jsonLd = [
    buildWebPageJsonLd({
      path: "/faqs",
      title: "Frequently Asked Questions — AD Graphics & Company",
      description:
        "Clear answers on ADG's Kolkata studio, Ripon Street workshop, quotations, and installation.",
    }),
    buildFaqJsonLd(allFaqs),
  ];

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow="FREQUENTLY ASKED QUESTIONS"
        title="DIRECT ANSWERS FOR BUYERS & ARCHITECTS."
        description="Straightforward explanations covering our Kolkata locations, specification-backed quoting, material durability, and turnkey execution workflow."
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "FAQs", path: "/faqs" },
        ]}
      />

      <section className="bg-[#EFEEE9] text-[#090909]">
        <div className="mx-auto max-w-[1140px] px-4 py-16 sm:px-6 lg:px-10 lg:py-24 space-y-12">
          {MASTER_FAQS.map((group) => (
            <div key={group.category}>
              <h2 className="border-b border-[#090909]/15 pb-3 pub-mono text-xs font-semibold uppercase tracking-[0.18em] text-[#705717]">
                {group.category}
              </h2>
              <div className="mt-4 space-y-3">
                {group.items.map((faq) => (
                  <details
                    key={faq.question}
                    className="group border border-[#090909]/15 bg-[#FFFFFF] p-6"
                  >
                    <summary className="flex cursor-pointer list-none items-center justify-between gap-4 pub-display text-lg font-semibold">
                      <span>{faq.question}</span>
                      <span
                        aria-hidden="true"
                        className="pub-mono text-sm text-[#705717] transition-transform group-open:rotate-45"
                      >
                        +
                      </span>
                    </summary>
                    <p className="mt-3 border-t border-[#090909]/10 pt-3 text-sm leading-relaxed text-[#4A4943]">
                      {faq.answer}
                    </p>
                  </details>
                ))}
              </div>
            </div>
          ))}

          <div className="border border-[#090909]/15 bg-[#090909] p-8 text-[#EFEEE9]">
            <h2 className="pub-display text-2xl font-bold">
              Have a project-specific technical question?
            </h2>
            <p className="mt-2 text-sm text-[#A7A59E]">
              Send your facade photo or floor plan via our quotation portal for
              review by our engineering desk.
            </p>
            <Link
              href="/quote"
              className="mt-5 inline-flex items-center gap-2 bg-[#D4AF37] px-6 py-3 pub-mono text-xs font-semibold uppercase tracking-[0.16em] text-[#090909]"
            >
              <span>Request a Quote</span>
              <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}
