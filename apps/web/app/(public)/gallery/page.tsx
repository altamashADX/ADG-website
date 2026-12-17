import type { Metadata } from "next";
import { GalleryClient } from "@/components/public/GalleryClient";
import { PageHero } from "@/components/public/PageHero";
import { SITE_URL } from "@/lib/adg-data";
import { ADG_GALLERY_PHOTOS } from "@/lib/adg-media";
import { buildWebPageJsonLd } from "@/lib/seo";

export const metadata: Metadata = {
  title: "Completed Work & Workshop Gallery",
  description:
    "Explore real AD Graphics & Company installations across Kolkata: LED storefront fascia, 3D channel letters, ACP cladding, CNC jali cutting, commercial interiors, and workshop fabrication.",
  alternates: { canonical: `${SITE_URL}/gallery` },
  openGraph: {
    title: "Completed Work & Workshop Gallery | ADG Kolkata",
    description:
      "24 verified installation and Ripon Street workshop photographs from AD Graphics & Company.",
    url: `${SITE_URL}/gallery`,
  },
};

export default function GalleryPage() {
  const jsonLd = buildWebPageJsonLd({
    path: "/gallery",
    title: "Completed Work & Workshop Gallery — AD Graphics & Company",
    description:
      "Real completed signage, interior execution, CNC jali, and workshop fabrication photographs from AD Graphics & Company.",
  });

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow="EXECUTED WORKS & WORKSHOP ARCHIVE"
        title="INSTALLATION & WORKSHOP GALLERY."
        description="Completed commercial signage, retail & hospitality interiors, CNC jali panels, ACP facade cladding, and workshop fabrication from AD Graphics & Company."
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Gallery", path: "/gallery" },
        ]}
      />

      <section className="bg-[#10100F] text-[#EFEEE9]">
        <div className="mx-auto max-w-[1440px] px-4 py-16 sm:px-6 lg:px-10 lg:py-24">
          <GalleryClient photos={ADG_GALLERY_PHOTOS} />
        </div>
      </section>
    </>
  );
}
