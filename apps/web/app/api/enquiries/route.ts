import { NextRequest, NextResponse } from "next/server";

const API_BASE_URL = (
  process.env.API_BASE_URL ||
  process.env.NEXT_PUBLIC_API_BASE_URL ||
  "http://127.0.0.1:8000/api/v1"
).replace(/\/+$/, "");

export async function POST(request: NextRequest) {
  try {
    const contentType = request.headers.get("content-type") || "";
    const forwardHeaders = new Headers();

    const forwardedFor = request.headers.get("x-forwarded-for");
    if (forwardedFor) forwardHeaders.set("x-forwarded-for", forwardedFor);
    const userAgent = request.headers.get("user-agent");
    if (userAgent) forwardHeaders.set("user-agent", userAgent);

    let upstreamRes: Response;

    if (contentType.includes("multipart/form-data")) {
      const formData = await request.formData();
      upstreamRes = await fetch(`${API_BASE_URL}/public/enquiries`, {
        method: "POST",
        headers: forwardHeaders,
        body: formData,
        cache: "no-store",
      });
    } else {
      const bodyText = await request.text();
      forwardHeaders.set("content-type", "application/json");
      upstreamRes = await fetch(`${API_BASE_URL}/public/enquiries`, {
        method: "POST",
        headers: forwardHeaders,
        body: bodyText,
        cache: "no-store",
      });
    }

    const payload = await upstreamRes.json().catch(() => ({
      detail: "Unexpected response from enquiry service.",
    }));

    return NextResponse.json(payload, { status: upstreamRes.status });
  } catch {
    return NextResponse.json(
      {
        detail:
          "The enquiry server is currently unreachable. Please call +91 98310 62459 or reach us via WhatsApp so your request is handled immediately.",
      },
      { status: 503 },
    );
  }
}
