import type { Metadata } from "next";
import { Check } from "lucide-react";
import { EnquiryForm } from "@/components/public/EnquiryForm";
import { PageHero } from "@/components/public/PageHero";
import { EXECUTION_PROCESS, SITE_URL } from "@/lib/adg-data";
import { buildWebPageJsonLd } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Request a Project Quotation",
  description:
    "Submit site dimensions, locality, budget band, and drawings/photos to receive a specification-backed project quotation from AD Graphics & Company in Kolkata.",
  alternates: { canonical: `${SITE_URL}/quote` },
  openGraph: {
    title: "Request a Project Quotation | AD Graphics & Company Kolkata",
    description:
      "Submit project dimensions and drawings for LED signage, 3D letters, CNC jali, or commercial interiors in Kolkata.",
    url: `${SITE_URL}/quote`,
  },
};

const RFQ_CHECKLIST = [
  "Approximate facade span, signage height, or floor carpet area (sq. ft.)",
  "Kolkata / West Bengal project locality and floor/access notes",
  "Daylight photo of the site or architectural floor plan / vector logo",
  "Target installation or commercial launch window",
] as const;

export default function QuotePage() {
  const jsonLd = buildWebPageJsonLd({
    path: "/quote",
    title: "Request a Project Quotation — AD Graphics & Company",
    description:
      "Submit project dimensions and site briefs for signage, fabrication, or commercial interior execution in Kolkata.",
  });

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow="REQUEST A QUOTATION · RFQ"
        title="SPECIFICATION-BACKED PROJECT ESTIMATION."
        description="Provide your project dimensions, site location, and optional reference drawings. ADG issues itemised BOQ estimates backed by verified materials rather than vague lump sums."
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Request a Quote", path: "/quote" },
        ]}
      />

      <section className="bg-[#10100F] text-[#EFEEE9]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10 lg:py-24">
          <div className="grid grid-cols-1 gap-10 lg:grid-cols-12">
            <div className="space-y-6 lg:col-span-4">
              <div className="border border-white/15 bg-[#090909] p-6">
                <p className="pub-mono text-[10px] uppercase tracking-[0.2em] text-[#D4AF37]">
                  WHAT HELPS ACCURACY
                </p>
                <h2 className="mt-2 pub-display text-2xl font-bold">
                  Quotation Readiness Checklist
                </h2>
                <ul className="mt-4 space-y-3">
                  {RFQ_CHECKLIST.map((item) => (
                    <li
                      key={item}
                      className="flex items-start gap-2.5 text-sm text-[#A7A59E]"
                    >
                      <Check
                        className="mt-0.5 h-4 w-4 shrink-0 text-[#D4AF37]"
                        aria-hidden="true"
                      />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="border border-white/15 bg-[#090909] p-6">
                <p className="pub-mono text-[10px] uppercase tracking-[0.2em] text-[#D4AF37]">
                  POST-SUBMISSION PROCESS
                </p>
                <ol className="mt-4 space-y-3">
                  {EXECUTION_PROCESS.slice(0, 4).map((phase) => (
                    <li key={phase.step} className="text-xs text-[#A7A59E]">
                      <span className="pub-mono font-semibold text-[#EFEEE9]">
                        {phase.step}. {phase.title}
                      </span>{" "}
                      — {phase.deliverable}
                    </li>
                  ))}
                </ol>
              </div>
            </div>

            <div className="lg:col-span-8">
              <EnquiryForm
                heading="Detailed Project Brief & Drawing Upload"
                subheading="All enquiries are logged persistently with an instant reference number for tracking."
              />
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
