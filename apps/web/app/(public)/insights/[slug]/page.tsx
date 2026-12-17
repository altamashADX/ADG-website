import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowUpRight } from "lucide-react";
import { PageHero } from "@/components/public/PageHero";
import { SocialShareBar } from "@/components/public/SocialShareBar";
import { SITE_URL } from "@/lib/adg-data";
import {
  getInsightBySlug,
  TECHNICAL_INSIGHTS,
} from "@/lib/projects-and-insights";
import { buildArticleJsonLd } from "@/lib/seo";
import { getServiceBySlug } from "@/lib/services-catalog";

export async function generateStaticParams() {
  return TECHNICAL_INSIGHTS.map((a) => ({ slug: a.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const article = getInsightBySlug(slug);
  if (!article) return {};
  const canonicalUrl = `${SITE_URL}/insights/${article.slug}`;
  return {
    title: article.seoTitle,
    description: article.seoDescription,
    alternates: { canonical: canonicalUrl },
    openGraph: {
      title: article.seoTitle,
      description: article.seoDescription,
      url: canonicalUrl,
      type: "article",
      locale: "en_IN",
      images: [
        {
          url: "/images/work/3d-channel-letters-workshop-samples.webp",
          width: 1050,
          height: 1400,
          alt: article.title,
        },
      ],
    },
    twitter: {
      card: "summary_large_image",
      title: article.seoTitle,
      description: article.seoDescription,
      images: ["/images/work/3d-channel-letters-workshop-samples.webp"],
    },
  };
}

export default async function InsightArticlePage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const article = getInsightBySlug(slug);
  if (!article) notFound();

  const relatedServices = article.relatedServiceSlugs
    .map((s) => getServiceBySlug(s))
    .filter((s) => s !== undefined);

  const jsonLd = buildArticleJsonLd({
    slug: article.slug,
    title: article.title,
    description: article.seoDescription,
  });

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <PageHero
        eyebrow={`${article.code} · ${article.category}`}
        title={article.title}
        description={article.excerpt}
        breadcrumbs={[
          { name: "Home", path: "/" },
          { name: "Insights", path: "/insights" },
          { name: article.title, path: `/insights/${article.slug}` },
        ]}
        theme="light"
      />

      <article className="bg-[#FFFFFF] text-[#090909]">
        <div className="mx-auto max-w-[1000px] px-4 py-16 sm:px-6 lg:px-10 lg:py-20">
          <div className="space-y-10">
            {article.sections.map((section) => (
              <section key={section.heading} className="space-y-4">
                <h2 className="pub-display text-2xl font-bold tracking-tight sm:text-3xl">
                  {section.heading}
                </h2>
                {section.paragraphs.map((p) => (
                  <p
                    key={p}
                    className="text-base leading-relaxed text-[#4A4943]"
                  >
                    {p}
                  </p>
                ))}
                {section.bullets && (
                  <ul className="space-y-2 border-l-2 border-[#9B7C2D] bg-[#EFEEE9] p-5 text-sm text-[#090909]">
                    {section.bullets.map((b) => (
                      <li key={b}>• {b}</li>
                    ))}
                  </ul>
                )}
              </section>
            ))}
          </div>

          <div className="mt-14 border-t border-[#090909]/15 pt-8">
            <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#705717]">
              APPLY THIS SPECIFICATION
            </p>
            <div className="mt-4 flex flex-wrap gap-3">
              {relatedServices.map((srv) => (
                <Link
                  key={srv.slug}
                  href={`/services/${srv.slug}`}
                  className="inline-flex items-center gap-1.5 border border-[#090909] px-4 py-2.5 pub-mono text-xs uppercase tracking-[0.14em] hover:bg-[#090909] hover:text-[#EFEEE9]"
                >
                  <span>{srv.title}</span>
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              ))}
              <Link
                href="/quote"
                className="inline-flex items-center gap-1.5 bg-[#090909] px-5 py-2.5 pub-mono text-xs font-semibold uppercase tracking-[0.14em] text-[#EFEEE9] hover:bg-[#9B7C2D] hover:text-[#090909]"
              >
                <span>Request a Quote</span>
              </Link>
            </div>

            <div className="mt-8">
              <SocialShareBar
                url={`${SITE_URL}/insights/${article.slug}`}
                title={`${article.title} — AD Graphics & Company`}
                theme="light"
                label="SHARE TECHNICAL GUIDE"
              />
            </div>
          </div>
        </div>
      </article>
    </>
  );
}
