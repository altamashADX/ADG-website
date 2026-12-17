"use client";

import {
  useEffect,
  useRef,
  useState,
  type ChangeEvent,
  type FormEvent,
} from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Loader2,
  Paperclip,
  Phone,
  Send,
} from "lucide-react";
import { ADG_BUSINESS } from "@/lib/adg-data";
import { captureAttribution, trackAdgEvent } from "@/lib/analytics";
import { PRIORITY_SERVICES } from "@/lib/services-catalog";

interface EnquiryFormProps {
  defaultService?: string;
  theme?: "dark" | "light";
  compact?: boolean;
  heading?: string;
  subheading?: string;
}

const BUDGET_BANDS = [
  "Under INR 1 Lakh",
  "INR 1 Lakh – 3 Lakhs",
  "INR 3 Lakhs – 10 Lakhs",
  "INR 10 Lakhs – 25 Lakhs",
  "INR 25 Lakhs+",
  "To be estimated after site survey",
] as const;

const DISCOVERY_SOURCES = [
  "Google Search",
  "Google Maps / Business Profile",
  "AI Search (ChatGPT / Gemini / Perplexity)",
  "Instagram",
  "LinkedIn",
  "Facebook",
  "Architect / Partner Referral",
  "Existing / Repeat Client",
  "Other",
] as const;

const MAX_FILE_BYTES = 5 * 1024 * 1024;

export function EnquiryForm({
  defaultService = "",
  theme = "dark",
  compact = false,
  heading = "Project Brief & Quotation Request",
  subheading = "Share dimensions, site locality, and brief details. Our studio and estimation team responds with specification-backed guidance.",
}: EnquiryFormProps) {
  const isDark = theme === "dark";
  const formStartFired = useRef(false);
  const renderedAtRef = useRef<number>(0);

  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [company, setCompany] = useState("");
  const [email, setEmail] = useState("");
  const [serviceRequired, setServiceRequired] = useState(
    defaultService || PRIORITY_SERVICES[0].title,
  );
  const [projectLocation, setProjectLocation] = useState("");
  const [approximateDimensions, setApproximateDimensions] = useState("");
  const [indicativeBudget, setIndicativeBudget] = useState("");
  const [discoverySource, setDiscoverySource] = useState("");
  const [projectDescription, setProjectDescription] = useState("");
  const [attachment, setAttachment] = useState<File | null>(null);
  const [honeypot, setHoneypot] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [confirmation, setConfirmation] = useState<{
    referenceCode: string;
    submittedAt: string;
    message: string;
  } | null>(null);

  useEffect(() => {
    renderedAtRef.current = Date.now();
  }, []);

  const handleFirstInteraction = () => {
    if (!formStartFired.current) {
      formStartFired.current = true;
      trackAdgEvent("form_start", { service_interest: serviceRequired });
    }
  };

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] ?? null;
    if (!file) {
      setAttachment(null);
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setErrorMessage("Attachment must be 5 MB or smaller.");
      e.target.value = "";
      setAttachment(null);
      return;
    }
    setErrorMessage(null);
    setAttachment(file);
  };

  const handleSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setErrorMessage(null);
    setSubmitting(true);

    try {
      const attribution = captureAttribution();
      const formData = new FormData();
      formData.append("name", name.trim());
      formData.append("phone", phone.trim());
      if (company.trim()) formData.append("company", company.trim());
      if (email.trim()) formData.append("email", email.trim());
      formData.append("service_required", serviceRequired.trim());
      formData.append("project_location", projectLocation.trim());
      if (approximateDimensions.trim()) {
        formData.append("approximate_dimensions", approximateDimensions.trim());
      }
      if (indicativeBudget.trim()) {
        formData.append("indicative_budget", indicativeBudget.trim());
      }
      if (discoverySource.trim()) {
        formData.append("discovery_source", discoverySource.trim());
      }
      formData.append("project_description", projectDescription.trim());
      formData.append("source_url", attribution.source_url);
      formData.append("landing_page", attribution.landing_page);
      formData.append("referrer", attribution.referrer);
      formData.append("utm_source", attribution.utm_source);
      formData.append("utm_medium", attribution.utm_medium);
      formData.append("utm_campaign", attribution.utm_campaign);
      formData.append("website_url", honeypot);
      formData.append("form_rendered_at_ms", String(renderedAtRef.current));
      if (attachment) {
        formData.append("attachment", attachment);
      }

      trackAdgEvent("form_submit", { service_interest: serviceRequired });

      const response = await fetch("/api/enquiries", {
        method: "POST",
        body: formData,
      });

      const data = (await response.json().catch(() => ({}))) as {
        detail?: string;
        reference_code?: string;
        submitted_at?: string;
        message?: string;
      };

      if (!response.ok || !data.reference_code) {
        throw new Error(
          data.detail ||
            "We could not log your enquiry right now. Please call +91 98310 62459 directly.",
        );
      }

      trackAdgEvent(
        "generate_lead",
        {
          service_interest: serviceRequired,
          has_attachment: Boolean(attachment),
        },
        data.reference_code,
      );

      setConfirmation({
        referenceCode: data.reference_code,
        submittedAt: data.submitted_at || new Date().toISOString(),
        message:
          data.message ||
          "Your project enquiry has been logged with AD Graphics & Company.",
      });
    } catch (err) {
      setErrorMessage(
        err instanceof Error
          ? err.message
          : "Submission failed. Please call +91 98310 62459 directly.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  const containerCls = isDark
    ? "border border-white/15 bg-[#10100F] text-[#EFEEE9]"
    : "border border-[#090909]/15 bg-[#FFFFFF] text-[#090909]";
  const labelCls = isDark
    ? "block pub-mono text-[10px] uppercase tracking-[0.16em] text-[#A7A59E] mb-1.5"
    : "block pub-mono text-[10px] uppercase tracking-[0.16em] text-[#4A4943] mb-1.5";
  const inputCls = isDark
    ? "w-full border border-white/20 bg-[#090909] px-3.5 py-2.5 text-sm text-[#EFEEE9] placeholder:text-[#A7A59E]/55 focus:border-[#D4AF37] focus:outline-none"
    : "w-full border border-[#090909]/20 bg-[#EFEEE9]/50 px-3.5 py-2.5 text-sm text-[#090909] placeholder:text-[#4A4943]/60 focus:border-[#705717] focus:outline-none";

  if (confirmation) {
    return (
      <div className={`${containerCls} p-6 sm:p-8`} role="status" aria-live="polite">
        <div className="flex items-start gap-3">
          <CheckCircle2
            className="mt-0.5 h-6 w-6 shrink-0 text-[#D4AF37]"
            aria-hidden="true"
          />
          <div>
            <p className="pub-mono text-[11px] uppercase tracking-[0.18em] text-[#D4AF37]">
              Enquiry Logged · Confirmed
            </p>
            <h3 className="mt-1 pub-display text-2xl font-bold">
              Reference: {confirmation.referenceCode}
            </h3>
            <p className="mt-2 text-sm opacity-85">{confirmation.message}</p>
            <p className="mt-3 pub-mono text-xs opacity-70">
              Need an urgent site visit? Call{" "}
              <a href={ADG_BUSINESS.phoneHref} className="underline">
                {ADG_BUSINESS.phoneDisplay}
              </a>{" "}
              and quote reference{" "}
              <span className="font-semibold">{confirmation.referenceCode}</span>.
            </p>
            <button
              type="button"
              onClick={() => {
                setConfirmation(null);
                setName("");
                setPhone("");
                setCompany("");
                setEmail("");
                setProjectLocation("");
                setApproximateDimensions("");
                setIndicativeBudget("");
                setProjectDescription("");
                setAttachment(null);
                renderedAtRef.current = Date.now();
              }}
              className="mt-5 border border-current/25 px-4 py-2 pub-mono text-[11px] uppercase tracking-[0.15em] hover:border-[#D4AF37]"
            >
              Submit Another Brief
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <form
      onSubmit={handleSubmit}
      onFocus={handleFirstInteraction}
      className={`${containerCls} p-6 sm:p-8`}
      noValidate
    >
      <div className="border-b border-current/10 pb-5">
        <p className="pub-mono text-[10px] uppercase tracking-[0.2em] text-[#D4AF37]">
          {isDark ? (
            <span className="text-[#D4AF37]">ADG INTAKE PIPELINE</span>
          ) : (
            <span className="text-[#705717]">ADG INTAKE PIPELINE</span>
          )}
        </p>
        <h3 className="mt-1.5 pub-display text-2xl font-bold tracking-tight sm:text-3xl">
          {heading}
        </h3>
        <p className="mt-2 text-sm opacity-75">{subheading}</p>
      </div>

      {/* Honeypot anti-spam trap */}
      <div className="hidden" aria-hidden="true">
        <label htmlFor="adg-website-url">Leave empty</label>
        <input
          id="adg-website-url"
          name="website_url"
          type="text"
          tabIndex={-1}
          autoComplete="off"
          value={honeypot}
          onChange={(e) => setHoneypot(e.target.value)}
        />
      </div>

      <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="enq-name" className={labelCls}>
            Full Name *
          </label>
          <input
            id="enq-name"
            name="name"
            type="text"
            required
            minLength={2}
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Your name"
            className={inputCls}
          />
        </div>

        <div>
          <label htmlFor="enq-phone" className={labelCls}>
            Phone / WhatsApp *
          </label>
          <input
            id="enq-phone"
            name="phone"
            type="tel"
            required
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="+91 98XXX XXXXX"
            className={inputCls}
          />
        </div>

        <div>
          <label htmlFor="enq-company" className={labelCls}>
            Company / Brand Name
          </label>
          <input
            id="enq-company"
            name="company"
            type="text"
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            placeholder="Organisation or store name"
            className={inputCls}
          />
        </div>

        <div>
          <label htmlFor="enq-email" className={labelCls}>
            Email Address
          </label>
          <input
            id="enq-email"
            name="email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Optional for quotation PDF"
            className={inputCls}
          />
        </div>

        <div>
          <label htmlFor="enq-service" className={labelCls}>
            Service Required *
          </label>
          <select
            id="enq-service"
            name="service_required"
            required
            value={serviceRequired}
            onChange={(e) => setServiceRequired(e.target.value)}
            className={inputCls}
          >
            {PRIORITY_SERVICES.map((srv) => (
              <option key={srv.slug} value={srv.title}>
                {srv.title}
              </option>
            ))}
            <option value="Design + Turnkey Multi-Pillar Scope">
              Design + Turnkey Multi-Pillar Scope
            </option>
          </select>
        </div>

        <div>
          <label htmlFor="enq-location" className={labelCls}>
            Project Site Location *
          </label>
          <input
            id="enq-location"
            name="project_location"
            type="text"
            required
            value={projectLocation}
            onChange={(e) => setProjectLocation(e.target.value)}
            placeholder="e.g., Park Street / Salt Lake Sector V, Kolkata"
            className={inputCls}
          />
        </div>

        {!compact && (
          <>
            <div>
              <label htmlFor="enq-dimensions" className={labelCls}>
                Approximate Dimensions / Area
              </label>
              <input
                id="enq-dimensions"
                name="approximate_dimensions"
                type="text"
                value={approximateDimensions}
                onChange={(e) => setApproximateDimensions(e.target.value)}
                placeholder="e.g., 14 ft x 3.5 ft fascia or 1,400 sq. ft."
                className={inputCls}
              />
            </div>

            <div>
              <label htmlFor="enq-budget" className={labelCls}>
                Indicative Budget Range
              </label>
              <select
                id="enq-budget"
                name="indicative_budget"
                value={indicativeBudget}
                onChange={(e) => setIndicativeBudget(e.target.value)}
                className={inputCls}
              >
                <option value="">Select indicative budget (optional)</option>
                {BUDGET_BANDS.map((band) => (
                  <option key={band} value={band}>
                    {band}
                  </option>
                ))}
              </select>
            </div>

            <div className="sm:col-span-2">
              <label htmlFor="enq-discovery" className={labelCls}>
                How Did You Find Us?
              </label>
              <select
                id="enq-discovery"
                name="discovery_source"
                value={discoverySource}
                onChange={(e) => setDiscoverySource(e.target.value)}
                className={inputCls}
              >
                <option value="">Select source (optional)</option>
                {DISCOVERY_SOURCES.map((source) => (
                  <option key={source} value={source}>
                    {source}
                  </option>
                ))}
              </select>
            </div>
          </>
        )}

        <div className="sm:col-span-2">
          <label htmlFor="enq-description" className={labelCls}>
            Project Scope &amp; Requirements *
          </label>
          <textarea
            id="enq-description"
            name="project_description"
            required
            minLength={10}
            rows={compact ? 3 : 4}
            value={projectDescription}
            onChange={(e) => setProjectDescription(e.target.value)}
            placeholder="Describe storefront, signage style, interior fit-out, or fabrication requirements and target schedule..."
            className={inputCls}
          />
        </div>

        {!compact && (
          <div className="sm:col-span-2">
            <label htmlFor="enq-attachment" className={labelCls}>
              Reference Drawing / Site Photo (PDF, PNG, JPG, WEBP, DXF, DWG · Max 5 MB)
            </label>
            <label
              htmlFor="enq-attachment"
              className={`flex cursor-pointer items-center justify-between gap-3 border border-dashed px-4 py-3 text-xs ${
                isDark
                  ? "border-white/25 bg-[#090909] text-[#A7A59E] hover:border-[#D4AF37]"
                  : "border-[#090909]/25 bg-[#EFEEE9]/40 text-[#4A4943] hover:border-[#705717]"
              }`}
            >
              <span className="inline-flex items-center gap-2 truncate">
                <Paperclip className="h-4 w-4 shrink-0 text-[#D4AF37]" aria-hidden="true" />
                <span>
                  {attachment
                    ? `${attachment.name} (${Math.round(attachment.size / 1024)} KB)`
                    : "Attach facade photo, floor plan, or vector artwork (optional)"}
                </span>
              </span>
              <span className="pub-mono text-[10px] uppercase tracking-wider text-[#D4AF37]">
                Browse
              </span>
            </label>
            <input
              id="enq-attachment"
              name="attachment"
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.webp,.dxf,.dwg"
              onChange={handleFileChange}
              className="sr-only"
            />
          </div>
        )}
      </div>

      {errorMessage && (
        <div
          role="alert"
          className="mt-4 flex items-start gap-2.5 border border-red-500/45 bg-red-950/35 px-4 py-3 text-xs text-red-200"
        >
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" aria-hidden="true" />
          <div>
            <p className="font-medium">{errorMessage}</p>
            <p className="mt-1 opacity-85">
              Direct phone/WhatsApp:{" "}
              <a href={ADG_BUSINESS.phoneHref} className="underline">
                {ADG_BUSINESS.phoneDisplay}
              </a>
            </p>
          </div>
        </div>
      )}

      <div className="mt-6 flex flex-wrap items-center justify-between gap-4">
        <button
          type="submit"
          disabled={submitting}
          className="inline-flex items-center gap-2.5 border border-[#D4AF37] bg-[#D4AF37] px-6 py-3.5 pub-mono text-xs font-semibold uppercase tracking-[0.18em] text-[#090909] transition-colors hover:bg-[#EFEEE9] hover:border-[#EFEEE9] disabled:opacity-60"
        >
          {submitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              <span>Submitting Brief...</span>
            </>
          ) : (
            <>
              <span>Submit Project Enquiry</span>
              <Send className="h-3.5 w-3.5" aria-hidden="true" />
            </>
          )}
        </button>

        <a
          href={ADG_BUSINESS.phoneHref}
          onClick={() => trackAdgEvent("click_call", { location: "enquiry_form" })}
          className="inline-flex items-center gap-2 pub-mono text-xs opacity-80 hover:text-[#D4AF37]"
        >
          <Phone className="h-3.5 w-3.5 text-[#D4AF37]" aria-hidden="true" />
          <span>Or call {ADG_BUSINESS.phoneDisplay}</span>
        </a>
      </div>
    </form>
  );
}
