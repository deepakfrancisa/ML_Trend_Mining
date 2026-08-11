"use client";

import { useState } from "react";
import RequireAuth from "@/components/RequireAuth";
import AdminShell from "@/components/AdminShell";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";
import { SummaryReport } from "@/components/SummaryReport";
import { Summary } from "@/lib/types";

interface AdminAnalysis {
  id: number;
  code: string;
  owner_email: string;
  dataset_filename: string;
  status: string;
  stage: string;
  total_topics: number;
  total_documents: number;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
  has_summary: boolean;
}

function ReportModal({ analysis, onClose }: { analysis: AdminAnalysis; onClose: () => void }) {
  const { data, loading, error } = useApiData<Summary>(`/api/admin/analyses/${analysis.id}/summary/`);

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-slate-900/40 p-4 sm:p-8"
      onClick={onClose}
    >
      <div
        className="w-full max-w-3xl rounded-xl bg-white p-6 shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Summary Report</h2>
            <p className="text-sm text-slate-500">
              {analysis.code} &middot; {analysis.owner_email} &middot; {analysis.dataset_filename}
            </p>
          </div>
          <button className="btn-secondary" onClick={onClose}>
            Close
          </button>
        </div>

        {loading && <LoadingState />}
        {error && <ErrorState message={error} />}
        {data && <SummaryReport data={data} />}
      </div>
    </div>
  );
}

function AnalysesContent() {
  const { data, loading, error } = useApiData<AdminAnalysis[]>("/api/admin/analyses/");
  const [reportAnalysis, setReportAnalysis] = useState<AdminAnalysis | null>(null);

  return (
    <div>
      <PageHeader title="Analysis Reports" subtitle="All analyses run across the platform (read-only)." />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && (
        <div className="card overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase text-slate-400">
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Dataset</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Topics</th>
                <th className="px-4 py-3">View Report</th>
                <th className="px-4 py-3">Created</th>
              </tr>
            </thead>
            <tbody>
              {data.map((a) => (
                <tr key={a.id} className="border-b border-slate-100 last:border-0">
                  <td className="px-4 py-3 font-medium">{a.code}</td>
                  <td className="px-4 py-3">{a.owner_email}</td>
                  <td className="px-4 py-3">{a.dataset_filename}</td>
                  <td className="px-4 py-3">
                    {a.status}
                    {a.status === "failed" && a.error_message && (
                      <span className="ml-1 text-xs text-rose-500">({a.error_message})</span>
                    )}
                  </td>
                  <td className="px-4 py-3">{a.total_topics || "-"}</td>
                  <td className="px-4 py-3">
                    {a.has_summary ? (
                      <button className="btn-secondary" onClick={() => setReportAnalysis(a)}>
                        View Report
                      </button>
                    ) : (
                      <span className="text-xs text-slate-400">Not available</span>
                    )}
                  </td>
                  <td className="px-4 py-3">{new Date(a.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {reportAnalysis && <ReportModal analysis={reportAnalysis} onClose={() => setReportAnalysis(null)} />}
    </div>
  );
}

export default function AdminAnalysesPage() {
  return (
    <RequireAuth adminOnly>
      <AdminShell>
        <AnalysesContent />
      </AdminShell>
    </RequireAuth>
  );
}
