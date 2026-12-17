"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { ArrowUpRight, Menu, Phone, X } from "lucide-react";
import { AdgLogo } from "@/components/public/AdgLogo";
import { ADG_BUSINESS } from "@/lib/adg-data";
import { trackAdgEvent } from "@/lib/analytics";

const NAV_LINKS = [
  { href: "/projects", label: "WORK" },
  { href: "/services", label: "SERVICES" },
  { href: "/capabilities", label: "CAPABILITIES" },
  { href: "/studio", label: "STUDIO" },
  { href: "/insights", label: "INSIGHTS" },
  { href: "/faqs", label: "FAQ" },
  { href: "/contact", label: "CONTACT" },
] as const;

export function PublicHeader() {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-white/10 bg-[#090909]/95 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-[1440px] items-center justify-between gap-4 px-4 sm:px-6 lg:px-10">
          {/* Left: Primary Editorial Navigation */}
          <nav
            aria-label="Primary site navigation"
            className="hidden items-center gap-4 xl:gap-5 lg:flex"
          >
            {NAV_LINKS.map((item) => {
              const isActive =
                pathname === item.href ||
                pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`whitespace-nowrap pub-mono text-[11px] tracking-[0.16em] transition-colors focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#D4AF37] ${
                    isActive
                      ? "text-[#D4AF37]"
                      : "text-[#EFEEE9]/85 hover:text-[#D4AF37]"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>

          {/* Mobile Brand + Menu Toggle */}
          <div className="flex items-center gap-3 lg:hidden">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open site navigation"
              className="inline-flex h-9 w-9 items-center justify-center border border-white/15 bg-[#10100F] text-[#EFEEE9] transition-colors hover:border-[#D4AF37]"
            >
              <Menu className="h-4 w-4" aria-hidden="true" />
            </button>
            <Link
              href="/"
              className="flex items-center gap-2 pub-display text-sm font-bold tracking-[-0.02em] text-[#EFEEE9]"
            >
              <AdgLogo className="h-7 w-auto" priority alt="" />
              <span>
                ADG <span className="text-[#D4AF37]">KOLKATA</span>
              </span>
            </Link>
          </div>

          {/* Center: ADG Monogram Logo */}
          <Link
            href="/"
            aria-label="AD Graphics & Company Home"
            className="hidden shrink-0 items-center gap-2.5 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#D4AF37] lg:flex"
          >
            <AdgLogo className="h-8 w-auto" priority />
            <span className="hidden whitespace-nowrap pub-mono text-[10px] uppercase tracking-[0.22em] text-[#A7A59E] xl:inline">
              ADG · KOLKATA
            </span>
          </Link>

          {/* Right: Phone + Request Quote Pill CTA */}
          <div className="flex shrink-0 items-center gap-3">
            <a
              href={ADG_BUSINESS.phoneHref}
              onClick={() => trackAdgEvent("click_call", { location: "header" })}
              className="hidden items-center gap-1.5 whitespace-nowrap pub-mono text-[11px] tracking-[0.12em] text-[#A7A59E] transition-colors hover:text-[#EFEEE9] xl:inline-flex"
            >
              <Phone className="h-3.5 w-3.5 text-[#D4AF37]" aria-hidden="true" />
              <span>{ADG_BUSINESS.phoneDisplay}</span>
            </a>

            <Link
              href="/quote"
              onClick={() =>
                trackAdgEvent("request_quote", { location: "header_cta" })
              }
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border border-[#EFEEE9]/35 bg-[#10100F] px-4 py-2 pub-mono text-[10px] font-medium uppercase tracking-[0.18em] text-[#EFEEE9] transition-colors hover:border-[#D4AF37] hover:bg-[#D4AF37] hover:text-[#090909] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#D4AF37]"
            >
              <span>REQUEST QUOTE</span>
              <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </header>

      {/* Mobile Drawer rendered outside backdrop-blur header so fixed full-screen overlay works cleanly */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-50 flex lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Mobile navigation"
        >
          <div
            className="fixed inset-0 bg-[#090909]/85 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <div className="relative z-10 flex h-full w-80 max-w-[88vw] flex-col justify-between overflow-y-auto border-r border-white/15 bg-[#090909] p-6 shadow-2xl">
            <div>
              <div className="flex items-center justify-between border-b border-white/10 pb-4">
                <div className="flex items-center gap-2.5">
                  <AdgLogo className="h-8 w-auto" alt="" />
                  <div>
                    <p className="pub-display text-base font-bold text-[#EFEEE9]">
                      AD Graphics &amp; Company
                    </p>
                    <p className="pub-mono text-[10px] uppercase tracking-[0.18em] text-[#D4AF37]">
                      Design · Signage · Fabrication
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setMobileOpen(false)}
                  aria-label="Close navigation menu"
                  className="inline-flex h-8 w-8 items-center justify-center border border-white/15 text-[#EFEEE9]"
                >
                  <X className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>

              <ul className="mt-6 space-y-2">
                <li>
                  <Link
                    href="/"
                    onClick={() => setMobileOpen(false)}
                    className="block border-b border-white/10 py-2.5 pub-display text-lg font-medium text-[#EFEEE9] hover:text-[#D4AF37]"
                  >
                    Home
                  </Link>
                </li>
                <li>
                  <Link
                    href="/about"
                    onClick={() => setMobileOpen(false)}
                    className="block border-b border-white/10 py-2.5 pub-display text-lg font-medium text-[#EFEEE9] hover:text-[#D4AF37]"
                  >
                    About ADG
                  </Link>
                </li>
                {NAV_LINKS.map((item) => (
                  <li key={item.href}>
                    <Link
                      href={item.href}
                      onClick={() => setMobileOpen(false)}
                      className="block border-b border-white/10 py-2.5 pub-display text-lg font-medium text-[#EFEEE9] hover:text-[#D4AF37]"
                    >
                      {item.label}
                    </Link>
                  </li>
                ))}
                <li>
                  <Link
                    href="/gallery"
                    onClick={() => setMobileOpen(false)}
                    className="block border-b border-white/10 py-2.5 pub-display text-lg font-medium text-[#EFEEE9] hover:text-[#D4AF37]"
                  >
                    Gallery Archive
                  </Link>
                </li>
              </ul>
            </div>

            <div className="space-y-3 border-t border-white/10 pt-5">
              <p className="pub-mono text-[10px] uppercase tracking-[0.16em] text-[#A7A59E]">
                Kolkata Studio &amp; Factory
              </p>
              <a
                href={ADG_BUSINESS.phoneHref}
                onClick={() =>
                  trackAdgEvent("click_call", { location: "mobile_drawer" })
                }
                className="block pub-mono text-xs text-[#D4AF37]"
              >
                {ADG_BUSINESS.phoneDisplay}
              </a>
              <Link
                href="/quote"
                onClick={() => setMobileOpen(false)}
                className="inline-flex w-full items-center justify-center border border-[#D4AF37] bg-[#D4AF37] px-4 py-3 pub-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-[#090909]"
              >
                Start Your Project
              </Link>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
