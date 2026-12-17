import { bindings, defineConfig, defineWorker } from "cf/config";
import { createWorkersCacheConfig } from "@vinext/cloudflare/cache/config";

const cache = await createWorkersCacheConfig();

export default defineConfig({
  accountId: "61fa77e70361d2e8ffc098dd0db4af1c",
  worker: defineWorker({
    ...cache,
    name: "adg-website",
    entrypoint: "vinext/server/fetch-handler",
    compatibilityDate: "2026-12-17",
    compatibilityFlags: ["nodejs_compat"],
    domains: ["www.adgraphicscompany.com"],
    assets: {
      htmlHandling: "none",
      notFoundHandling: "none",
      runWorkerFirst: ["/*", "!/_next/static/*", "!/*/_next/static/*"],
    },
    observability: {
      enabled: true,
      logs: { enabled: true, headSamplingRate: 1 },
      traces: { enabled: true, headSamplingRate: 0.05 },
    },
    env: {
      ...cache.env,
      ASSETS: bindings.assets(),
      IMAGES: bindings.images(),
      DB: bindings.d1({
        name: "adg-enquiries-db",
        id: "4fa4d2e6-62ce-4f54-bc6a-431801c69786",
      }),
      NEXT_PUBLIC_SITE_URL: bindings.text("https://www.adgraphicscompany.com"),
      NEXT_PUBLIC_GA_MEASUREMENT_ID: bindings.text("G-SWLDQK38KB"),
      NEXT_PUBLIC_CLARITY_PROJECT_ID: bindings.text("zun9ozvud9"),
      NEXT_PUBLIC_LINKEDIN_URL: bindings.text(
        "https://www.linkedin.com/company/108173515",
      ),
      NEXT_PUBLIC_INSTAGRAM_URL: bindings.text(
        "https://www.instagram.com/ad_graphics_company",
      ),
      NEXT_PUBLIC_FACEBOOK_URL: bindings.text(
        "https://www.facebook.com/profile.php?id=61571565508892",
      ),
    },
  }),
});
