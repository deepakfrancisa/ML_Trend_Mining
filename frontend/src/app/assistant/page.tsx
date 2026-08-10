"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import RequireAuth from "@/components/RequireAuth";
import TopNav from "@/components/TopNav";
import { GlobalSidebar } from "@/components/Sidebar";
import api from "@/lib/api";
import { Analysis } from "@/lib/types";

function AssistantPickerContent() {
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<Analysis[]>("/api/analysis/").then((resp) => {
      const list = Array.isArray(resp.data) ? resp.data : (resp.data as any).results ?? [];
      setAnalyses(list.filter((a: Analysis) => a.status === "completed"));
      setLoading(false);
    });
  }, []);

  return (
    <div className="flex min-h-screen flex-col">
      <TopNav />
      <div className="flex flex-1">
        <GlobalSidebar />
        <main className="flex-1 p-6">
          <h1 className="text-xl font-semibold text-slate-900">AI Research Assistant</h1>
          <p className="mt-1 text-sm text-slate-500">Choose a completed analysis to chat about.</p>
          <div className="mt-6 space-y-3">
            {loading && <p className="text-sm text-slate-400">Loading...</p>}
            {!loading && analyses.length === 0 && (
              <p className="text-sm text-slate-400">
                No completed analyses yet. Run an analysis first from the Datasets page.
              </p>
            )}
            {analyses.map((a) => (
              <Link
                key={a.id}
                href={`/analysis/${a.id}/assistant`}
                className="card block p-4 hover:border-brand-400"
              >
                <p className="font-medium text-slate-900">{a.code}</p>
                <p className="text-xs text-slate-400">{a.dataset_filename} · {a.total_topics} topics</p>
              </Link>
            ))}
          </div>
        </main>
      </div>
    </div>
  );
}

export default function AssistantPickerPage() {
  return (
    <RequireAuth>
      <AssistantPickerContent />
    </RequireAuth>
  );
}
