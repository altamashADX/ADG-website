import type { Metadata } from "next";
import { PageHero } from "@/components/public/PageHero";
import { ADG_BUSINESS, SITE_URL } from "@/lib/adg-data";
import { buildWebPageJsonLd } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Privacy Policy | AD Graphics & Company — Kolkata",
  description:
    "How AD Graphics & Company collects, validates, stores, and protects project enquiry data and uploaded drawings.",
  alternates: { canonical: `${SITE_URL}/privacy-policy` },
};

export default function PrivacyPolicyPage() {
  const jsonLd = buildWebPageJsonLd({
    path: "/privacy-policy",
    title: "Privacy Policy — AD Graphics & Company",
    description:
      "Enquiry data handling and privacy practices for AD Graphics & Company, Kolkata.",
  });

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow="LEGAL · DATA GOVERNANCE"
        title="PRIVACY POLICY."
        description="Transparency on how project enquiry details, uploaded technical drawings, and campaign attribution parameters are handled."
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Privacy Policy", path: "/privacy-policy" },
        ]}
        theme="light"
      />

      <section className="bg-[#FFFFFF] text-[#090909]">
        <div className="mx-auto max-w-[960px] space-y-8 px-4 py-16 text-sm leading-relaxed text-[#4A4943] sm:px-6 lg:px-10">
          <div>
            <h2 className="pub-display text-xl font-bold text-[#090909]">
              1. Information We Collect
            </h2>
            <p className="mt-2">
              When you submit a project brief or request a quotation on{" "}
              <span className="font-medium text-[#090909]">
                {ADG_BUSINESS.siteUrl}
              </span>
              , we collect the contact and project details you provide (name,
              phone number, company name, optional email, service interest,
              site location, approximate dimensions, budget band, project
              description, and optional drawing/photo attachments), together with
              page/UTM attribution metadata to understand how visitors reach our
              studio.
            </p>
          </div>

          <div>
            <h2 className="pub-display text-xl font-bold text-[#090909]">
              2. How We Use Enquiry Data
            </h2>
            <p className="mt-2">
              Submitted enquiries are used strictly to assess technical
              feasibility, schedule site surveys in Kolkata or West Bengal,
              prepare BOQ quotations, and manage commercial project delivery. We
              do not sell or rent client contact data to third parties, and we
              do not transmit personally identifiable form values to analytics
              platforms.
            </p>
          </div>

          <div>
            <h2 className="pub-display text-xl font-bold text-[#090909]">
              3. Uploaded Reference Files &amp; Drawings
            </h2>
            <p className="mt-2">
              Uploaded reference files (PDF, PNG, JPG, WEBP, DXF, DWG) are
              validated by file signature and stored in access-controlled
              storage outside public web directories solely for estimation and
              engineering review.
            </p>
          </div>

          <div>
            <h2 className="pub-display text-xl font-bold text-[#090909]">
              4. Contact for Data Requests
            </h2>
            <p className="mt-2">
              To update or request deletion of an enquiry record, call{" "}
              <a href={ADG_BUSINESS.phoneHref} className="underline text-[#090909]">
                {ADG_BUSINESS.phoneDisplay}
              </a>{" "}
              or visit our office at {ADG_BUSINESS.office.full}.
            </p>
          </div>
        </div>
      </section>
    </>
  );
}
