"use client";

import { useState } from "react";
import { Check, Copy, Share2 } from "lucide-react";
import { trackAdgEvent } from "@/lib/analytics";

interface SocialShareBarProps {
  url: string;
  title: string;
  theme?: "dark" | "light";
  label?: string;
}

export function SocialShareBar({
  url,
  title,
  theme = "dark",
  label = "SHARE THIS BRIEF",
}: SocialShareBarProps) {
  const [copied, setCopied] = useState(false);
  const isDark = theme === "dark";

  const encodedUrl = encodeURIComponent(url);
  const encodedTitle = encodeURIComponent(title);
  const encodedWhatsApp = encodeURIComponent(`${title} — ${url}`);

  const linkedInHref = `https://www.linkedin.com/sharing/share-offsite/?url=${encodedUrl}`;
  const facebookHref = `https://www.facebook.com/sharer/sharer.php?u=${encodedUrl}&t=${encodedTitle}`;
  const whatsappHref = `https://wa.me/?text=${encodedWhatsApp}`;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      trackAdgEvent("share_content", { channel: "copy_link", url });
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      // Ignore clipboard failures in restricted browsers
    }
  };

  const buttonClass = isDark
    ? "border border-white/20 bg-[#10100F] px-3 py-1.5 pub-mono text-[11px] uppercase tracking-[0.14em] text-[#EFEEE9] transition-colors hover:border-[#D4AF37] hover:text-[#D4AF37]"
    : "border border-[#090909]/20 bg-[#FFFFFF] px-3 py-1.5 pub-mono text-[11px] uppercase tracking-[0.14em] text-[#090909] transition-colors hover:border-[#090909] hover:bg-[#090909] hover:text-[#EFEEE9]";

  return (
    <div
      className={`border p-5 ${
        isDark
          ? "border-white/15 bg-[#090909] text-[#EFEEE9]"
          : "border-[#090909]/15 bg-[#EFEEE9] text-[#090909]"
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Share2
            className={`h-3.5 w-3.5 ${
              isDark ? "text-[#D4AF37]" : "text-[#705717]"
            }`}
            aria-hidden="true"
          />
          <p
            className={`pub-mono text-[10px] uppercase tracking-[0.18em] ${
              isDark ? "text-[#D4AF37]" : "text-[#705717]"
            }`}
          >
            {label}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <a
            href={linkedInHref}
            target="_blank"
            rel="noopener noreferrer"
            onClick={() =>
              trackAdgEvent("share_content", { channel: "linkedin", url })
            }
            className={buttonClass}
          >
            LinkedIn
          </a>
          <a
            href={facebookHref}
            target="_blank"
            rel="noopener noreferrer"
            onClick={() =>
              trackAdgEvent("share_content", { channel: "facebook", url })
            }
            className={buttonClass}
          >
            Facebook
          </a>
          <a
            href={whatsappHref}
            target="_blank"
            rel="noopener noreferrer"
            onClick={() =>
              trackAdgEvent("share_content", { channel: "whatsapp", url })
            }
            className={buttonClass}
          >
            WhatsApp
          </a>
          <button
            type="button"
            onClick={() => void handleCopy()}
            className={buttonClass}
          >
            <span className="inline-flex items-center gap-1.5">
              {copied ? (
                <Check className="h-3 w-3 text-[#D4AF37]" aria-hidden="true" />
              ) : (
                <Copy className="h-3 w-3" aria-hidden="true" />
              )}
              <span>{copied ? "Copied Link" : "Copy Link"}</span>
            </span>
          </button>
        </div>
      </div>
    </div>
  );
}
