"use client";

import { useEffect, useRef } from "react";
import { usePathname } from "next/navigation";
import Script from "next/script";
import { captureAttribution, hasAnalyticsConsent } from "@/lib/analytics";

const GA_ID =
  process.env.NEXT_PUBLIC_GA_MEASUREMENT_ID?.trim() || "G-SWLDQK38KB";
const CLARITY_ID =
  process.env.NEXT_PUBLIC_CLARITY_PROJECT_ID?.trim() || "zun9ozvud9";

export function AnalyticsBeacon() {
  const pathname = usePathname();
  const isInitialLoad = useRef(true);

  useEffect(() => {
    captureAttribution();

    if (isInitialLoad.current) {
      isInitialLoad.current = false;
      return;
    }

    if (hasAnalyticsConsent() && typeof window.gtag === "function" && GA_ID) {
      window.gtag("event", "page_view", {
        page_path: pathname,
        page_location: window.location.href,
      });
    }
  }, [pathname]);

  if (!GA_ID && !CLARITY_ID) {
    return null;
  }

  return (
    <>
      {GA_ID && (
        <>
          <Script
            src={`https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(GA_ID)}`}
            strategy="afterInteractive"
          />
          <Script id="adg-ga4-init" strategy="afterInteractive">
            {`
              window.dataLayer = window.dataLayer || [];
              function gtag(){dataLayer.push(arguments);}
              window.gtag = gtag;
              gtag('js', new Date());
              gtag('config', ${JSON.stringify(GA_ID)}, {
                anonymize_ip: true,
                send_page_view: true
              });
            `}
          </Script>
        </>
      )}

      {CLARITY_ID && (
        <Script id="adg-clarity-init" strategy="afterInteractive">
          {`
            (function(c,l,a,r,i,t,y){
              try {
                if (window.localStorage.getItem("adg_analytics_consent_v1") === "denied") return;
              } catch (e) {}
              c[a]=c[a]||function(){(c[a].q=c[a].q||[]).push(arguments)};
              t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i+"?ref=bwt";
              y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);
            })(window, document, "clarity", "script", ${JSON.stringify(CLARITY_ID)});
          `}
        </Script>
      )}
    </>
  );
}
