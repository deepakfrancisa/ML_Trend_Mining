"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import api, { apiErrorMessage } from "@/lib/api";
import { useToast } from "./Toast";

interface NavItem {
  label: string;
  href: string;
}

function NavLink({ item }: { item: NavItem }) {
  const pathname = usePathname();
  const active = pathname === item.href || pathname?.startsWith(item.href + "/");
  return (
    <Link
      href={item.href}
      className={`block rounded-lg px-3 py-2 text-sm transition ${
        active ? "bg-brand-800 text-white" : "text-slate-600 hover:bg-slate-100"
      }`}
    >
      {item.label}
    </Link>
  );
}

export function GlobalSidebar() {
  const items: NavItem[] = [
    { label: "Dashboard", href: "/dashboard" },
    { label: "Datasets", href: "/dataset" },
    { label: "AI Assistant", href: "/assistant" },
  ];
  return (
    <aside className="hidden w-56 shrink-0 border-r border-slate-200 bg-white p-3 sm:block">
      <nav className="space-y-1">
        {items.map((item) => (
          <NavLink key={item.href} item={item} />
        ))}
      </nav>
    </aside>
  );
}

export function AnalysisSidebar({ analysisId, analysisCode }: { analysisId: number; analysisCode?: string }) {
  const base = `/analysis/${analysisId}`;
  const router = useRouter();
  const { show } = useToast();
  const [deleting, setDeleting] = useState(false);

  async function handleDelete() {
    if (!window.confirm(`Delete analysis ${analysisCode ?? analysisId}? This cannot be undone.`)) return;
    setDeleting(true);
    try {
      await api.delete(`/api/analysis/${analysisId}/`);
      show("Analysis deleted.", "success");
      router.push("/dashboard");
    } catch (err) {
      show(apiErrorMessage(err, "Could not delete analysis."), "error");
      setDeleting(false);
    }
  }

  const globalItems: NavItem[] = [
    { label: "Dashboard", href: "/dashboard" },
    { label: "Datasets", href: "/dataset" },
  ];
  const moduleItems: NavItem[] = [
    { label: "Data Preprocessing", href: `${base}/preprocessing` },
    { label: "Topic Modeling", href: `${base}/topic-modeling` },
    { label: "Topic Distribution", href: `${base}/distribution` },
    { label: "Topic Keywords", href: `${base}/keywords` },
    { label: "Topic Trends", href: `${base}/trends` },
    { label: "Emerging Topics", href: `${base}/emerging` },
    { label: "Most Covered Topics", href: `${base}/most-covered` },
    { label: "Less Covered Topics", href: `${base}/less-covered` },
    { label: "Topic Relationships", href: `${base}/relationships` },
    { label: "Explainable AI", href: `${base}/explainable-ai` },
    { label: "Research Gaps", href: `${base}/research-gaps` },
    { label: "Research Suggestions", href: `${base}/suggestions` },
    { label: "Summary", href: `${base}/summary` },
    { label: "AI Assistant", href: `${base}/assistant` },
  ];

  return (
    <aside className="hidden w-64 shrink-0 overflow-y-auto border-r border-slate-200 bg-white p-3 sm:block">
      <nav className="space-y-1">
        {globalItems.map((item) => (
          <NavLink key={item.href} item={item} />
        ))}
      </nav>
      <div className="mt-4 border-t border-slate-200 pt-3">
        <p className="px-3 pb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
          {analysisCode ?? "Analysis"}
        </p>
        <nav className="space-y-1">
          {moduleItems.map((item) => (
            <NavLink key={item.href} item={item} />
          ))}
        </nav>
      </div>
      <div className="mt-4 border-t border-slate-200 pt-3">
        <button
          onClick={handleDelete}
          disabled={deleting}
          className="block w-full rounded-lg px-3 py-2 text-left text-sm text-rose-600 hover:bg-rose-50 disabled:opacity-50"
        >
          {deleting ? "Deleting..." : "Delete Analysis"}
        </button>
      </div>
    </aside>
  );
}
