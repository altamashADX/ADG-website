import type { Metadata } from "next";
import { PageHero } from "@/components/public/PageHero";
import { ADG_BUSINESS, SITE_URL } from "@/lib/adg-data";
import { buildWebPageJsonLd } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Terms & Conditions | AD Graphics & Company — Kolkata",
  description:
    "Website usage terms, quotation validity, site survey conditions, and intellectual property terms for AD Graphics & Company, Kolkata.",
  alternates: { canonical: `${SITE_URL}/terms-and-conditions` },
};

export default function TermsPage() {
  const jsonLd = buildWebPageJsonLd({
    path: "/terms-and-conditions",
    title: "Terms & Conditions — AD Graphics & Company",
    description:
      "Commercial quotation terms and website usage conditions for AD Graphics & Company.",
  });

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow="LEGAL · COMMERCIAL TERMS"
        title="TERMS & CONDITIONS."
        description="Governing terms for website use, indicative project enquiries, physical site verification, and commercial execution proposals."
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Terms & Conditions", path: "/terms-and-conditions" },
        ]}
        theme="light"
      />

      <section className="bg-[#FFFFFF] text-[#090909]">
        <div className="mx-auto max-w-[960px] space-y-8 px-4 py-16 text-sm leading-relaxed text-[#4A4943] sm:px-6 lg:px-10">
          <div>
            <h2 className="pub-display text-xl font-bold text-[#090909]">
              1. Indicative Estimates &amp; Site Surveys
            </h2>
            <p className="mt-2">
              Information on this website describes AD Graphics &amp; Company&apos;s
              capabilities and material systems. Any preliminary cost estimate
              remains subject to physical site measurement, structural surface
              inspection, electrical access verification, and a formal written
              BOQ quotation issued by ADG.
            </p>
          </div>

          <div>
            <h2 className="pub-display text-xl font-bold text-[#090909]">
              2. Design Drawings &amp; Specifications
            </h2>
            <p className="mt-2">
              Shop drawings, CNC toolpaths, and elevation concepts prepared by
              ADG remain the intellectual property of AD Graphics &amp; Company
              unless otherwise agreed in a commercial contract. Client-supplied
              trademarks and vector artwork remain the property of the
              respective client.
            </p>
          </div>

          <div>
            <h2 className="pub-display text-xl font-bold text-[#090909]">
              3. Governing Jurisdiction
            </h2>
            <p className="mt-2">
              All commercial agreements and disputes arising from services
              rendered by {ADG_BUSINESS.legalName} ({ADG_BUSINESS.office.full})
              are governed by the laws of India with jurisdiction in Kolkata,
              West Bengal.
            </p>
          </div>
        </div>
      </section>
    </>
  );
}
