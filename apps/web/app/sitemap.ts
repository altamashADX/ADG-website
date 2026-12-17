import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/adg-data";
import {
  PORTFOLIO_DOSSIERS,
  TECHNICAL_INSIGHTS,
} from "@/lib/projects-and-insights";
import { PRIORITY_SERVICES } from "@/lib/services-catalog";

export default function sitemap(): MetadataRoute.Sitemap {
  const staticPaths = [
    { path: "/", priority: 1.0, changeFrequency: "weekly" as const },
    { path: "/about", priority: 0.8, changeFrequency: "monthly" as const },
    { path: "/studio", priority: 0.8, changeFrequency: "monthly" as const },
    { path: "/capabilities", priority: 0.9, changeFrequency: "monthly" as const },
    { path: "/services", priority: 0.9, changeFrequency: "weekly" as const },
    { path: "/projects", priority: 0.8, changeFrequency: "weekly" as const },
    { path: "/gallery", priority: 0.7, changeFrequency: "monthly" as const },
    { path: "/insights", priority: 0.8, changeFrequency: "weekly" as const },
    { path: "/faqs", priority: 0.7, changeFrequency: "monthly" as const },
    { path: "/contact", priority: 0.9, changeFrequency: "monthly" as const },
    { path: "/quote", priority: 0.9, changeFrequency: "monthly" as const },
    { path: "/privacy-policy", priority: 0.3, changeFrequency: "yearly" as const },
    {
      path: "/terms-and-conditions",
      priority: 0.3,
      changeFrequency: "yearly" as const,
    },
  ];

  const serviceEntries: MetadataRoute.Sitemap = PRIORITY_SERVICES.map((srv) => ({
    url: `${SITE_URL}/services/${srv.slug}`,
    changeFrequency: "monthly",
    priority: 0.9,
  }));

  const projectEntries: MetadataRoute.Sitemap = PORTFOLIO_DOSSIERS.map((prj) => ({
    url: `${SITE_URL}/projects/${prj.slug}`,
    changeFrequency: "monthly",
    priority: 0.7,
  }));

  const insightEntries: MetadataRoute.Sitemap = TECHNICAL_INSIGHTS.map((ins) => ({
    url: `${SITE_URL}/insights/${ins.slug}`,
    changeFrequency: "monthly",
    priority: 0.7,
  }));

  return [
    ...staticPaths.map((item) => ({
      url: `${SITE_URL}${item.path}`,
      changeFrequency: item.changeFrequency,
      priority: item.priority,
    })),
    ...serviceEntries,
    ...projectEntries,
    ...insightEntries,
  ];
}
