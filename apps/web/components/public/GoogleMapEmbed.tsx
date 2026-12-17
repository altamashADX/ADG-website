"use client";

import { useState } from "react";
import { ArrowUpRight, MapPin, Navigation } from "lucide-react";
import { ADG_BUSINESS } from "@/lib/adg-data";
import { trackAdgEvent } from "@/lib/analytics";

type LocationKey = "office" | "factory";

export function GoogleMapEmbed({
  theme = "dark",
  defaultLocation = "office",
}: {
  theme?: "dark" | "light";
  defaultLocation?: LocationKey;
}) {
  const [active, setActive] = useState<LocationKey>(defaultLocation);
  const current =
    active === "office" ? ADG_BUSINESS.office : ADG_BUSINESS.factory;
  const isDark = theme === "dark";

  return (
    <div
      className={
        isDark
          ? "border border-white/15 bg-[#090909] text-[#EFEEE9]"
          : "border border-[#090909]/15 bg-[#FFFFFF] text-[#090909]"
      }
    >
      <div
        className={`flex flex-wrap items-center justify-between gap-4 border-b px-5 py-4 ${
          isDark ? "border-white/15" : "border-[#090909]/10"
        }`}
      >
        <div>
          <p
            className={`pub-mono text-[10px] uppercase tracking-[0.18em] ${
              isDark ? "text-[#D4AF37]" : "text-[#705717]"
            }`}
          >
            GOOGLE MAPS &amp; KOLKATA DIRECTIONS
          </p>
          <p className="mt-1 text-sm font-medium">{current.full}</p>
        </div>

        <div className="flex flex-wrap gap-2" role="group" aria-label="Select ADG Kolkata location">
          <button
            type="button"
            onClick={() => setActive("office")}
            aria-pressed={active === "office"}
            className={`px-3.5 py-2 pub-mono text-[11px] uppercase tracking-[0.14em] transition-colors ${
              active === "office"
                ? "bg-[#D4AF37] font-semibold text-[#090909]"
                : isDark
                  ? "border border-white/20 text-[#A7A59E] hover:border-[#D4AF37] hover:text-[#EFEEE9]"
                  : "border border-[#090909]/20 text-[#4A4943] hover:border-[#090909] hover:text-[#090909]"
            }`}
          >
            01 · Office (Muzaffar Ahmed St)
          </button>
          <button
            type="button"
            onClick={() => setActive("factory")}
            aria-pressed={active === "factory"}
            className={`px-3.5 py-2 pub-mono text-[11px] uppercase tracking-[0.14em] transition-colors ${
              active === "factory"
                ? "bg-[#D4AF37] font-semibold text-[#090909]"
                : isDark
                  ? "border border-white/20 text-[#A7A59E] hover:border-[#D4AF37] hover:text-[#EFEEE9]"
                  : "border border-[#090909]/20 text-[#4A4943] hover:border-[#090909] hover:text-[#090909]"
            }`}
          >
            02 · Factory (Ripon St)
          </button>
        </div>
      </div>

      <div className="relative aspect-[16/9] w-full bg-[#10100F] sm:aspect-[21/9]">
        <iframe
          key={current.embedUrl}
          src={current.embedUrl}
          title={`${ADG_BUSINESS.legalName} — ${current.label} (${current.full})`}
          loading="lazy"
          referrerPolicy="no-referrer-when-downgrade"
          className="h-full w-full border-0"
          allowFullScreen
        />
      </div>

      <div
        className={`flex flex-wrap items-center justify-between gap-4 border-t px-5 py-4 ${
          isDark ? "border-white/15" : "border-[#090909]/10"
        }`}
      >
        <div className="flex flex-wrap items-center gap-4 pub-mono text-xs">
          <a
            href={ADG_BUSINESS.office.mapUrl}
            target="_blank"
            rel="noopener noreferrer"
            onClick={() =>
              trackAdgEvent("click_maps", { location_type: "office" })
            }
            className="inline-flex items-center gap-1.5 text-[#D4AF37] hover:underline"
          >
            <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Studio Map (47B Muzaffar Ahmed St)</span>
            <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
          </a>

          <a
            href={ADG_BUSINESS.factory.mapUrl}
            target="_blank"
            rel="noopener noreferrer"
            onClick={() =>
              trackAdgEvent("click_maps", { location_type: "factory" })
            }
            className="inline-flex items-center gap-1.5 text-[#D4AF37] hover:underline"
          >
            <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Factory Map (8A Ripon St)</span>
            <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
          </a>
        </div>

        <a
          href={ADG_BUSINESS.gbpUrl}
          target="_blank"
          rel="noopener noreferrer"
          onClick={() =>
            trackAdgEvent("click_maps", { location_type: "google_business_profile" })
          }
          className={`inline-flex items-center gap-2 border px-4 py-2 pub-mono text-[11px] uppercase tracking-[0.14em] transition-colors ${
            isDark
              ? "border-[#D4AF37]/50 bg-[#D4AF37]/10 text-[#D4AF37] hover:bg-[#D4AF37] hover:text-[#090909]"
              : "border-[#090909] bg-[#090909] text-[#EFEEE9] hover:bg-[#9B7C2D] hover:text-[#090909]"
          }`}
        >
          <Navigation className="h-3.5 w-3.5" aria-hidden="true" />
          <span>
            {ADG_BUSINESS.hasCustomGbpUrl
              ? "Google Business Profile"
              : "Open Pin in Google Maps"}
          </span>
        </a>
      </div>
    </div>
  );
}
