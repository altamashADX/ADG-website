"use client";

import Link from "next/link";
import { MessageSquare, Phone, ArrowUpRight } from "lucide-react";
import { ADG_BUSINESS } from "@/lib/adg-data";
import { trackAdgEvent } from "@/lib/analytics";

export function MobileConversionBar() {
  return (
    <div
      className="fixed inset-x-0 bottom-0 z-40 border-t border-white/15 bg-[#090909]/95 px-3 py-2.5 backdrop-blur-md md:hidden"
      role="region"
      aria-label="Quick contact actions"
    >
      <div className="grid grid-cols-3 gap-2">
        <a
          href={ADG_BUSINESS.phoneHref}
          onClick={() => trackAdgEvent("click_call", { location: "mobile_bar" })}
          className="flex items-center justify-center gap-1.5 border border-white/20 bg-[#10100F] py-2.5 pub-mono text-[10px] font-medium uppercase tracking-[0.12em] text-[#EFEEE9]"
        >
          <Phone className="h-3.5 w-3.5 text-[#D4AF37]" aria-hidden="true" />
          <span>Call</span>
        </a>

        <a
          href={ADG_BUSINESS.whatsappHref}
          target="_blank"
          rel="noopener noreferrer"
          onClick={() =>
            trackAdgEvent("click_whatsapp", { location: "mobile_bar" })
          }
          className="flex items-center justify-center gap-1.5 border border-white/20 bg-[#10100F] py-2.5 pub-mono text-[10px] font-medium uppercase tracking-[0.12em] text-[#EFEEE9]"
        >
          <MessageSquare className="h-3.5 w-3.5 text-[#D4AF37]" aria-hidden="true" />
          <span>WhatsApp</span>
        </a>

        <Link
          href="/quote"
          onClick={() =>
            trackAdgEvent("request_quote", { location: "mobile_bar" })
          }
          className="flex items-center justify-center gap-1 border border-[#D4AF37] bg-[#D4AF37] py-2.5 pub-mono text-[10px] font-semibold uppercase tracking-[0.12em] text-[#090909]"
        >
          <span>Quote</span>
          <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
        </Link>
      </div>
    </div>
  );
}
