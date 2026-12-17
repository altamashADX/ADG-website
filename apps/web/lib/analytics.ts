"use client";

export interface AttributionSnapshot {
  source_url: string;
  landing_page: string;
  referrer: string;
  utm_source: string;
  utm_medium: string;
  utm_campaign: string;
}

const ATTRIBUTION_STORAGE_KEY = "adg_lead_attribution_v1";
const CONSENT_STORAGE_KEY = "adg_analytics_consent_v1";
const FIRED_PAGE_KEYS = new Set<string>();

declare global {
  interface Window {
    dataLayer?: unknown[];
    gtag?: (...args: unknown[]) => void;
  }
}

export function captureAttribution(): AttributionSnapshot {
  if (typeof window === "undefined") {
    return {
      source_url: "",
      landing_page: "",
      referrer: "",
      utm_source: "",
      utm_medium: "",
      utm_campaign: "",
    };
  }

  const currentUrl = window.location.href;
  const params = new URLSearchParams(window.location.search);

  let stored: Partial<AttributionSnapshot> = {};
  try {
    const raw = window.sessionStorage.getItem(ATTRIBUTION_STORAGE_KEY);
    if (raw) {
      stored = JSON.parse(raw) as Partial<AttributionSnapshot>;
    }
  } catch {
    stored = {};
  }

  const snapshot: AttributionSnapshot = {
    source_url: currentUrl.slice(0, 500),
    landing_page: (stored.landing_page || window.location.pathname).slice(0, 500),
    referrer: (stored.referrer || document.referrer || "").slice(0, 500),
    utm_source: (params.get("utm_source") || stored.utm_source || "").slice(0, 120),
    utm_medium: (params.get("utm_medium") || stored.utm_medium || "").slice(0, 120),
    utm_campaign: (params.get("utm_campaign") || stored.utm_campaign || "").slice(0, 160),
  };

  try {
    window.sessionStorage.setItem(
      ATTRIBUTION_STORAGE_KEY,
      JSON.stringify(snapshot),
    );
  } catch {
    // Ignore storage quota / privacy mode restrictions
  }

  return snapshot;
}

export function hasAnalyticsConsent(): boolean {
  if (typeof window === "undefined") return false;
  try {
    return window.localStorage.getItem(CONSENT_STORAGE_KEY) !== "denied";
  } catch {
    return true;
  }
}

export function setAnalyticsConsent(granted: boolean): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(
      CONSENT_STORAGE_KEY,
      granted ? "granted" : "denied",
    );
  } catch {
    // Ignore storage failures
  }
}

export type AdgAnalyticsEvent =
  | "generate_lead"
  | "form_start"
  | "form_submit"
  | "click_whatsapp"
  | "click_call"
  | "click_maps"
  | "click_social"
  | "share_content"
  | "view_service"
  | "view_project"
  | "request_quote";

export function trackAdgEvent(
  eventName: AdgAnalyticsEvent,
  params: Record<string, string | number | boolean> = {},
  dedupeKey?: string,
): void {
  if (typeof window === "undefined") return;
  if (!hasAnalyticsConsent()) return;

  if (dedupeKey) {
    const fullKey = `${eventName}:${dedupeKey}`;
    if (FIRED_PAGE_KEYS.has(fullKey)) return;
    FIRED_PAGE_KEYS.add(fullKey);
  }

  const attribution = captureAttribution();
  // Never transmit PII to analytics; only structural event and attribution dimensions
  const safePayload = {
    ...params,
    landing_page: attribution.landing_page || undefined,
    utm_source: attribution.utm_source || undefined,
    utm_medium: attribution.utm_medium || undefined,
    utm_campaign: attribution.utm_campaign || undefined,
  };

  if (typeof window.gtag === "function") {
    window.gtag("event", eventName, safePayload);
  } else if (Array.isArray(window.dataLayer)) {
    window.dataLayer.push({ event: eventName, ...safePayload });
  }
}
