import { Suspense, type ReactNode } from "react";
import { AnalyticsBeacon } from "@/components/public/AnalyticsBeacon";
import { IntroLoader } from "@/components/public/IntroLoader";
import { MobileConversionBar } from "@/components/public/MobileConversionBar";
import { PublicFooter } from "@/components/public/PublicFooter";
import { PublicHeader } from "@/components/public/PublicHeader";
import { ScrollProgressRail } from "@/components/public/ScrollMotion3D";

export default function PublicLayout({ children }: { children: ReactNode }) {
  return (
    <div className="pub-shell flex min-h-screen flex-col bg-[#090909] text-[#EFEEE9]">
      <a
        href="#public-main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:border focus:border-[#D4AF37] focus:bg-[#090909] focus:px-4 focus:py-2 focus:pub-mono focus:text-xs focus:text-[#EFEEE9]"
      >
        Skip to content
      </a>

      <IntroLoader />
      <ScrollProgressRail />
      <PublicHeader />
      <main id="public-main" className="min-w-0 flex-1 pb-16 md:pb-0">
        {children}
      </main>
      <PublicFooter />
      <MobileConversionBar />

      <Suspense fallback={null}>
        <AnalyticsBeacon />
      </Suspense>
    </div>
  );
}
