"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { RefreshCw } from "lucide-react";
import { osApiFetch } from "@/lib/os-client";

interface CmsProjectSummary {
  id: string;
  slug: string;
  title: string;
  pillar: string;
  imagery_status: string;
  is_published: boolean;
}

export function CmsManagerPanel() {
  const [projects, setProjects] = useState<CmsProjectSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [authRequired, setAuthRequired] = useState(false);

  const fetchCmsProjects = useCallback(async (): Promise<{
    authRequired: boolean;
    projects: CmsProjectSummary[];
  }> => {
    try {
      const res = await osApiFetch("cms/projects");
      if (res.status === 401 || res.status === 403) {
        return { authRequired: true, projects: [] };
      }
      if (res.ok) {
        const rows = (await res.json()) as CmsProjectSummary[];
        return { authRequired: false, projects: rows };
      }
    } catch {
      // Ignore unreachable backend in offline static preview
    }
    return { authRequired: false, projects: [] };
  }, []);

  const loadCms = async () => {
    setLoading(true);
    const result = await fetchCmsProjects();
    setAuthRequired(result.authRequired);
    setProjects(result.projects);
    setLoading(false);
  };

  useEffect(() => {
    let active = true;
    void fetchCmsProjects().then((result) => {
      if (!active) return;
      setAuthRequired(result.authRequired);
      setProjects(result.projects);
      setLoading(false);
    });
    return () => {
      active = false;
    };
  }, [fetchCmsProjects]);

  return (
    <section className="border-b border-adx-border bg-adx-card px-4 py-4 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-adx-gold">
            PUBLIC WEBSITE CMS &amp; SEO GOVERNANCE
          </p>
          <p className="mt-0.5 text-xs text-adx-secondary">
            Manage published portfolio dossiers, verified project imagery,
            technical insights, and service SEO metadata via{" "}
            <span className="font-mono">/api/v1/cms/*</span>.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadCms()}
          className="inline-flex h-8 items-center gap-1.5 rounded-[3px] border border-adx-border bg-adx-muted px-3 font-mono text-[10px] uppercase tracking-wider text-adx-primary hover:border-adx-gold"
        >
          <RefreshCw className="h-3 w-3" aria-hidden="true" />
          <span>Sync CMS</span>
        </button>
      </div>

      {loading ? (
        <p className="mt-3 font-mono text-xs text-adx-secondary">
          Checking CMS API...
        </p>
      ) : authRequired ? (
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-[3px] border border-adx-border bg-adx-muted/50 px-4 py-3 text-xs">
          <span className="text-adx-secondary">
            Sign in with administration permissions to publish portfolio items
            and SEO metadata updates.
          </span>
          <Link
            href="/os/login"
            className="rounded-[3px] border border-adx-gold bg-adx-gold px-3 py-1.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-[#090909]"
          >
            Sign In
          </Link>
        </div>
      ) : (
        <div className="mt-3 text-xs text-adx-secondary">
          {projects.length === 0 ? (
            <p className="font-mono">
              0 custom DB portfolio records yet (public site currently renders
              verified dossier templates).
            </p>
          ) : (
            <ul className="space-y-1.5 font-mono">
              {projects.map((p) => (
                <li key={p.id}>
                  {p.slug} — {p.title} ({p.is_published ? "Published" : "Draft"})
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}
