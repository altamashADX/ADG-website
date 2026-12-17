import type { Metadata } from "next";
import { ArrowUpRight, MapPin, MessageSquare, Phone } from "lucide-react";
import { EnquiryForm } from "@/components/public/EnquiryForm";
import { GoogleMapEmbed } from "@/components/public/GoogleMapEmbed";
import { PageHero } from "@/components/public/PageHero";
import { ADG_BUSINESS, SITE_URL } from "@/lib/adg-data";
import { buildLocalBusinessJsonLd, buildWebPageJsonLd } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Contact Studio & Factory",
  description:
    "Contact AD Graphics & Company at 47B, Muzaffar Ahmed Street (Office) or 8A Ripon Street (Factory), Kolkata 700016, or call +91 98310 62459.",
  alternates: { canonical: `${SITE_URL}/contact` },
  openGraph: {
    title: "Contact AD Graphics & Company | Kolkata Office & Factory",
    description:
      "47B, Muzaffar Ahmed Street & 8A Ripon Street, Kolkata 700016 · +91 98310 62459.",
    url: `${SITE_URL}/contact`,
  },
};

export default function ContactPage() {
  const jsonLd = [
    buildLocalBusinessJsonLd(),
    buildWebPageJsonLd({
      path: "/contact",
      title: "Contact AD Graphics & Company",
      description:
        "Kolkata office, fabrication workshop, verified phone, and direct enquiry intake.",
    }),
  ];

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow="CONTACT KOLKATA STUDIO & FACTORY"
        title="REACH AD GRAPHICS & COMPANY."
        description="Speak directly with our Kolkata design, estimation, and fabrication team for site visits, technical queries, or project briefings."
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Contact", path: "/contact" },
        ]}
      />

      <section className="bg-[#10100F] text-[#EFEEE9]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10 lg:py-24">
          <div className="grid grid-cols-1 gap-10 lg:grid-cols-12">
            <div className="space-y-6 lg:col-span-5">
              <div className="border border-white/15 bg-[#090909] p-6">
                <p className="pub-mono text-[10px] uppercase tracking-[0.2em] text-[#D4AF37]">
                  DIRECT LINE &amp; WHATSAPP
                </p>
                <a
                  href={ADG_BUSINESS.phoneHref}
                  className="mt-3 inline-flex items-center gap-2.5 pub-display text-2xl font-bold text-[#EFEEE9] hover:text-[#D4AF37]"
                >
                  <Phone className="h-5 w-5 text-[#D4AF37]" aria-hidden="true" />
                  <span>{ADG_BUSINESS.phoneDisplay}</span>
                </a>
                <div className="mt-4">
                  <a
                    href={ADG_BUSINESS.whatsappHref}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-2 border border-[#D4AF37]/50 bg-[#D4AF37]/10 px-4 py-2.5 pub-mono text-xs text-[#D4AF37] hover:bg-[#D4AF37] hover:text-[#090909]"
                  >
                    <MessageSquare className="h-4 w-4" aria-hidden="true" />
                    <span>Message on WhatsApp</span>
                  </a>
                </div>
              </div>

              <div className="border border-white/15 bg-[#090909] p-6">
                <div className="flex items-center gap-2 pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                  <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>{ADG_BUSINESS.office.label}</span>
                </div>
                <address className="mt-2 not-italic text-sm leading-relaxed text-[#EFEEE9]">
                  {ADG_BUSINESS.office.full}
                </address>
                <a
                  href={ADG_BUSINESS.office.mapUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-3 inline-flex items-center gap-1.5 pub-mono text-xs text-[#D4AF37] hover:underline"
                >
                  <span>Open in Google Maps</span>
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                </a>
              </div>

              <div className="border border-white/15 bg-[#090909] p-6">
                <div className="flex items-center gap-2 pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                  <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>{ADG_BUSINESS.factory.label}</span>
                </div>
                <address className="mt-2 not-italic text-sm leading-relaxed text-[#EFEEE9]">
                  {ADG_BUSINESS.factory.full}
                </address>
                <a
                  href={ADG_BUSINESS.factory.mapUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-3 inline-flex items-center gap-1.5 pub-mono text-xs text-[#D4AF37] hover:underline"
                >
                  <span>Open Factory Map</span>
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                </a>
              </div>

              {(ADG_BUSINESS.social.instagram ||
                ADG_BUSINESS.social.linkedin ||
                ADG_BUSINESS.social.facebook ||
                ADG_BUSINESS.hasCustomGbpUrl) && (
                <div className="border border-white/15 bg-[#090909] p-6">
                  <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                    VERIFIED SOCIAL &amp; GOOGLE BUSINESS PROFILE
                  </p>
                  <div className="mt-3 flex flex-wrap gap-2.5 pub-mono text-xs">
                    <a
                      href={ADG_BUSINESS.gbpUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 border border-white/20 px-3 py-1.5 text-[#EFEEE9] hover:border-[#D4AF37] hover:text-[#D4AF37]"
                    >
                      <span>Google Business Profile</span>
                      <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                    </a>
                    {ADG_BUSINESS.social.instagram && (
                      <a
                        href={ADG_BUSINESS.social.instagram}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 border border-white/20 px-3 py-1.5 text-[#EFEEE9] hover:border-[#D4AF37] hover:text-[#D4AF37]"
                      >
                        <span>Instagram</span>
                        <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </a>
                    )}
                    {ADG_BUSINESS.social.linkedin && (
                      <a
                        href={ADG_BUSINESS.social.linkedin}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 border border-white/20 px-3 py-1.5 text-[#EFEEE9] hover:border-[#D4AF37] hover:text-[#D4AF37]"
                      >
                        <span>LinkedIn</span>
                        <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </a>
                    )}
                    {ADG_BUSINESS.social.facebook && (
                      <a
                        href={ADG_BUSINESS.social.facebook}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 border border-white/20 px-3 py-1.5 text-[#EFEEE9] hover:border-[#D4AF37] hover:text-[#D4AF37]"
                      >
                        <span>Facebook</span>
                        <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </a>
                    )}
                  </div>
                </div>
              )}

              {ADG_BUSINESS.contactEmail && (
                <div className="border border-white/15 bg-[#090909] p-6">
                  <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                    VERIFIED EMAIL
                  </p>
                  <a
                    href={`mailto:${ADG_BUSINESS.contactEmail}`}
                    className="mt-2 inline-block pub-mono text-sm text-[#EFEEE9] hover:text-[#D4AF37]"
                  >
                    {ADG_BUSINESS.contactEmail}
                  </a>
                </div>
              )}

              <div className="border border-white/15 bg-[#090909] p-6">
                <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#A7A59E]">
                  PRIMARY SERVICE CORRIDORS
                </p>
                <p className="mt-2 text-xs leading-relaxed text-[#A7A59E]">
                  {ADG_BUSINESS.serviceArea.join(" · ")}
                </p>
              </div>
            </div>

            <div className="lg:col-span-7">
              <EnquiryForm
                heading="Send a Direct Enquiry"
                subheading="Include site locality, service type, and approximate dimensions so our estimation team can respond accurately."
              />
            </div>
          </div>
          <div className="mt-12">
            <GoogleMapEmbed theme="dark" defaultLocation="office" />
          </div>
        </div>
      </section>
    </>
  );
}
