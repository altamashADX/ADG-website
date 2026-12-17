import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowRight, Check } from "lucide-react";
import { ArchitecturalDiagram } from "@/components/public/ArchitecturalDiagram";
import { EnquiryForm } from "@/components/public/EnquiryForm";
import { PageHero } from "@/components/public/PageHero";
import { ProjectPhotoFrame } from "@/components/public/ProjectPhotoFrame";
import { ServiceViewTracker } from "@/components/public/ServiceViewTracker";
import { SocialShareBar } from "@/components/public/SocialShareBar";
import { EXECUTION_PROCESS, SITE_URL } from "@/lib/adg-data";
import { SERVICE_PHOTOS } from "@/lib/adg-media";
import {
  buildFaqJsonLd,
  buildServiceJsonLd,
  buildWebPageJsonLd,
} from "@/lib/seo";
import {
  getServiceBySlug,
  PRIORITY_SERVICES,
} from "@/lib/services-catalog";

export async function generateStaticParams() {
  return PRIORITY_SERVICES.map((srv) => ({ slug: srv.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const service = getServiceBySlug(slug);
  if (!service) return {};
  const servicePhoto = SERVICE_PHOTOS[service.slug];
  const ogImage = servicePhoto?.src || "/images/work/manyavar-heritage-led-fascia-kolkata.webp";
  return {
    title: service.seoTitle,
    description: service.seoDescription,
    alternates: { canonical: `${SITE_URL}/services/${service.slug}` },
    openGraph: {
      title: service.seoTitle,
      description: service.seoDescription,
      url: `${SITE_URL}/services/${service.slug}`,
      type: "website",
      locale: "en_IN",
      images: [
        {
          url: ogImage,
          alt: servicePhoto?.alt || service.title,
        },
      ],
    },
    twitter: {
      card: "summary_large_image",
      title: service.seoTitle,
      description: service.seoDescription,
      images: [ogImage],
    },
  };
}

export default async function ServiceDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const service = getServiceBySlug(slug);
  if (!service) notFound();

  const related = service.relatedSlugs
    .map((s) => getServiceBySlug(s))
    .filter((s) => s !== undefined);
  const servicePhoto = SERVICE_PHOTOS[service.slug];

  const jsonLd = [
    buildServiceJsonLd({
      slug: service.slug,
      title: service.title,
      description: service.seoDescription,
      serviceType: service.serviceType,
    }),
    buildWebPageJsonLd({
      path: `/services/${service.slug}`,
      title: service.seoTitle,
      description: service.seoDescription,
    }),
    buildFaqJsonLd([...service.aeoSections, ...service.faqs]),
  ];

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />
      <ServiceViewTracker slug={service.slug} title={service.title} />

      <PageHero
        eyebrow={`${service.code} · KOLKATA & WEST BENGAL`}
        title={service.title}
        description={service.summary}
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Services", path: "/services" },
          { name: service.title, path: `/services/${service.slug}` },
        ]}
      />

      {/* Local Context + Elevation Schematic */}
      <section className="bg-[#10100F] text-[#EFEEE9]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10 lg:py-20">
          <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-6">
              <p className="pub-mono text-[10px] uppercase tracking-[0.2em] text-[#D4AF37]">
                KOLKATA EXECUTION CONTEXT
              </p>
              <h2 className="mt-2 pub-display text-3xl font-bold tracking-tight">
                {service.localHeadline}
              </h2>
              <p className="mt-4 text-base leading-relaxed text-[#A7A59E]">
                {service.localContextNote}
              </p>

              <div className="mt-7 border border-white/15 bg-[#090909] p-6">
                <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                  REQUIRED FOR QUOTATION
                </p>
                <ul className="mt-3 space-y-2">
                  {service.quotationChecklist.map((item) => (
                    <li key={item} className="flex items-start gap-2 text-sm text-[#EFEEE9]/90">
                      <Check
                        className="mt-0.5 h-4 w-4 shrink-0 text-[#D4AF37]"
                        aria-hidden="true"
                      />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="lg:col-span-6">
              {servicePhoto ? (
                <ProjectPhotoFrame
                  src={servicePhoto.src}
                  alt={servicePhoto.alt}
                  width={servicePhoto.width}
                  height={servicePhoto.height}
                  code={service.code}
                  caption={servicePhoto.title}
                  theme="dark"
                  priority
                />
              ) : (
                <ArchitecturalDiagram
                  variant={service.diagramVariant}
                  code={service.code}
                  label={`${service.shortTitle.toUpperCase()} · TECHNICAL SECTION`}
                  theme="dark"
                />
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Material & Technical Comparison Table */}
      <section className="border-t border-[#090909]/10 bg-[#EFEEE9] text-[#090909]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10 lg:py-20">
          <p className="pub-mono text-[10px] uppercase tracking-[0.2em] text-[#705717]">
            TECHNICAL SPECIFICATION MATRIX
          </p>
          <h2 className="mt-2 pub-display text-3xl font-bold tracking-tight">
            {service.comparisonTitle}
          </h2>

          <div className="mt-6 overflow-x-auto border border-[#090909]/15 bg-[#FFFFFF]">
            <table className="w-full min-w-[680px] border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[#090909]/15 bg-[#090909] text-[#EFEEE9]">
                  {service.comparisonHeaders.map((header) => (
                    <th
                      key={header}
                      className="px-5 py-3.5 pub-mono text-[11px] font-medium uppercase tracking-[0.14em]"
                    >
                      {header}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {service.comparisonRows.map((row) => (
                  <tr
                    key={row.specification}
                    className="border-b border-[#090909]/10 last:border-b-0"
                  >
                    <td className="px-5 py-4 font-semibold text-[#090909]">
                      {row.specification}
                    </td>
                    <td className="px-5 py-4 text-[#4A4943]">{row.optionA}</td>
                    <td className="px-5 py-4 text-[#4A4943]">{row.optionB}</td>
                    <td className="px-5 py-4 text-[#090909]">{row.guidance}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* 9-Part AEO Direct Buyer Answers */}
      <section className="border-t border-[#090909]/10 bg-[#FFFFFF] text-[#090909]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10 lg:py-20">
          <p className="pub-mono text-[10px] uppercase tracking-[0.2em] text-[#705717]">
            ENGINEERING &amp; PROCUREMENT GUIDE
          </p>
          <h2 className="mt-2 pub-display text-3xl font-bold tracking-tight sm:text-4xl">
            Everything Buyers Ask About {service.shortTitle}
          </h2>

          <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
            {service.aeoSections.map((item, idx) => (
              <article
                key={item.question}
                className="border border-[#090909]/15 bg-[#EFEEE9]/55 p-6"
              >
                <span className="pub-mono text-[10px] font-semibold text-[#705717]">
                  0{idx + 1}
                </span>
                <h3 className="mt-2 pub-display text-xl font-bold leading-snug">
                  {item.question}
                </h3>
                <p className="mt-3 text-sm leading-relaxed text-[#4A4943]">
                  {item.answer}
                </p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Workflow Strip + Service FAQs */}
      <section className="border-t border-[#090909]/10 bg-[#EFEEE9] text-[#090909]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10">
          <h2 className="pub-display text-2xl font-bold">
            ADG Execution Sequence
          </h2>
          <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            {EXECUTION_PROCESS.map((step) => (
              <div
                key={step.step}
                className="border border-[#090909]/15 bg-[#FFFFFF] p-4"
              >
                <span className="pub-mono text-[10px] text-[#705717]">
                  {step.step}
                </span>
                <p className="mt-1 pub-display text-base font-bold">
                  {step.title}
                </p>
              </div>
            ))}
          </div>

          <div className="mt-12 grid grid-cols-1 gap-8 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <h2 className="pub-display text-2xl font-bold">
                Service FAQs
              </h2>
              <div className="mt-4 space-y-3">
                {service.faqs.map((faq) => (
                  <details
                    key={faq.question}
                    className="group border border-[#090909]/15 bg-[#FFFFFF] p-5"
                  >
                    <summary className="flex cursor-pointer list-none items-center justify-between gap-3 pub-display text-base font-semibold">
                      <span>{faq.question}</span>
                      <span className="pub-mono text-sm text-[#705717]">+</span>
                    </summary>
                    <p className="mt-3 border-t border-[#090909]/10 pt-3 text-sm text-[#4A4943]">
                      {faq.answer}
                    </p>
                  </details>
                ))}
              </div>

              {related.length > 0 && (
                <div className="mt-8">
                  <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#705717]">
                    RELATED SERVICES
                  </p>
                  <div className="mt-3 flex flex-wrap gap-2.5">
                    {related.map((rel) => (
                      <Link
                        key={rel.slug}
                        href={`/services/${rel.slug}`}
                        className="inline-flex items-center gap-1.5 border border-[#090909]/25 bg-[#FFFFFF] px-4 py-2 pub-mono text-xs hover:border-[#090909]"
                      >
                        <span>{rel.title}</span>
                        <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </Link>
                    ))}
                  </div>
                </div>
              )}

              <div className="mt-8">
                <SocialShareBar
                  url={`${SITE_URL}/services/${service.slug}`}
                  title={`${service.title} — AD Graphics & Company`}
                  theme="light"
                  label="SHARE SERVICE SPECIFICATION"
                />
              </div>
            </div>

            <div className="lg:col-span-6">
              <EnquiryForm
                defaultService={service.title}
                theme="light"
                heading={`Request Quote — ${service.shortTitle}`}
                subheading="Pre-filled for this service. Attach facade photos or CAD files for faster estimation."
              />
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
