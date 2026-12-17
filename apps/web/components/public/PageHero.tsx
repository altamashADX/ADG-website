import Link from "next/link";
import { buildBreadcrumbJsonLd } from "@/lib/seo";

interface BreadcrumbItem {
  name: string;
  path: string;
}

interface PageHeroProps {
  eyebrow: string;
  title: string;
  description: string;
  breadcrumbs: readonly BreadcrumbItem[];
  theme?: "dark" | "light";
}

export function PageHero({
  eyebrow,
  title,
  description,
  breadcrumbs,
  theme = "dark",
}: PageHeroProps) {
  const isDark = theme === "dark";
  const breadcrumbJsonLd = buildBreadcrumbJsonLd(breadcrumbs);

  return (
    <section
      className={`relative border-b ${
        isDark
          ? "border-white/15 bg-[#090909] text-[#EFEEE9]"
          : "border-[#090909]/15 bg-[#EFEEE9] text-[#090909]"
      }`}
    >
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbJsonLd) }}
      />

      <div
        className={`pointer-events-none absolute inset-0 ${
          isDark ? "pub-grid-dark" : "pub-grid-light"
        } opacity-45`}
        aria-hidden="true"
      />

      <div className="relative mx-auto max-w-[1440px] px-4 py-14 sm:px-6 lg:px-10 lg:py-20">
        <nav aria-label="Breadcrumb">
          <ol className="flex flex-wrap items-center gap-2 pub-mono text-[10px] uppercase tracking-[0.18em] opacity-75">
            {breadcrumbs.map((item, idx) => {
              const isLast = idx === breadcrumbs.length - 1;
              return (
                <li key={item.path} className="flex items-center gap-2">
                  {idx > 0 && <span aria-hidden="true">/</span>}
                  {isLast ? (
                    <span
                      aria-current="page"
                      className={isDark ? "text-[#D4AF37]" : "text-[#705717]"}
                    >
                      {item.name}
                    </span>
                  ) : (
                    <Link href={item.path} className="hover:underline">
                      {item.name}
                    </Link>
                  )}
                </li>
              );
            })}
          </ol>
        </nav>

        <p
          className={`mt-6 pub-mono text-[10px] uppercase tracking-[0.2em] ${
            isDark ? "text-[#D4AF37]" : "text-[#705717]"
          }`}
        >
          {eyebrow}
        </p>

        <h1 className="mt-3 max-w-5xl pub-display text-[clamp(2.25rem,5.5vw,5rem)] font-bold uppercase leading-[0.94] tracking-[-0.04em]">
          {title}
        </h1>

        <p
          className={`aeo-answer-first mt-5 max-w-2xl text-base leading-relaxed sm:text-lg ${
            isDark ? "text-[#A7A59E]" : "text-[#4A4943]"
          }`}
        >
          {description}
        </p>
      </div>
    </section>
  );
}
