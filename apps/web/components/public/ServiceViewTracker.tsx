"use client";

import { useEffect } from "react";
import { trackAdgEvent } from "@/lib/analytics";

export function ServiceViewTracker({ slug, title }: { slug: string; title: string }) {
  useEffect(() => {
    trackAdgEvent("view_service", { service_slug: slug, service_title: title }, slug);
  }, [slug, title]);

  return null;
}
