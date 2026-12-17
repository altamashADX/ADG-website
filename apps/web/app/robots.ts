import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/adg-data";

export default function robots(): MetadataRoute.Robots {
  const disallowed = ["/os", "/os/", "/api/"];
  const aiAndSearchAgents = [
    "Googlebot",
    "Bingbot",
    "OAI-SearchBot",
    "GPTBot",
    "PerplexityBot",
    "Google-Extended",
    "ClaudeBot",
    "Applebot-Extended",
  ];

  return {
    rules: [
      ...aiAndSearchAgents.map((userAgent) => ({
        userAgent,
        allow: "/",
        disallow: disallowed,
      })),
      {
        userAgent: "*",
        allow: "/",
        disallow: disallowed,
      },
    ],
    sitemap: `${SITE_URL}/sitemap.xml`,
    host: SITE_URL,
  };
}
