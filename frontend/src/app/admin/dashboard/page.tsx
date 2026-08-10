"use client";

import RequireAuth from "@/components/RequireAuth";
import AdminShell from "@/components/AdminShell";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";

interface Overview {
  total_users: number;
  total_datasets: number;
  total_analyses: number;
  completed_analyses: number;
  failed_analyses: number;
  processing_analyses: number;
  recent_activity: {
    id: number;
    code: string;
    owner_email: string;
    dataset_filename: string;
    status: string;
    total_topics: number;
    created_at: string;
  }[];
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="card p-5 text-center">
      <p className="text-2xl font-semibold text-brand-800">{value}</p>
      <p className="mt-1 text-xs text-slate-500">{label}</p>
    </div>
  );
}

function OverviewContent() {
  const { data, loading, error } = useApiData<Overview>("/api/admin/overview/");

  return (
    <div>
      <PageHeader title="Admin Overview" subtitle="Platform-wide statistics and recent activity." />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && (
        <>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
            <Stat label="Users" value={data.total_users} />
            <Stat label="Datasets" value={data.total_datasets} />
            <Stat label="Analyses" value={data.total_analyses} />
            <Stat label="Completed" value={data.completed_analyses} />
            <Stat label="Processing" value={data.processing_analyses} />
            <Stat label="Failed" value={data.failed_analyses} />
          </div>

          <div className="card mt-6 overflow-x-auto p-0">
            <h2 className="p-4 pb-0 text-sm font-semibold text-slate-700">Recent Activity</h2>
            <table className="mt-3 w-full text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase text-slate-400">
                  <th className="px-4 py-3">Code</th>
                  <th className="px-4 py-3">User</th>
                  <th className="px-4 py-3">Dataset</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Topics</th>
                  <th className="px-4 py-3">Created</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_activity.map((a) => (
                  <tr key={a.id} className="border-b border-slate-100 last:border-0">
                    <td className="px-4 py-3 font-medium">{a.code}</td>
                    <td className="px-4 py-3">{a.owner_email}</td>
                    <td className="px-4 py-3">{a.dataset_filename}</td>
                    <td className="px-4 py-3">{a.status}</td>
                    <td className="px-4 py-3">{a.total_topics || "-"}</td>
                    <td className="px-4 py-3">{new Date(a.created_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}

export default function AdminDashboardPage() {
  return (
    <RequireAuth adminOnly>
      <AdminShell>
        <OverviewContent />
      </AdminShell>
    </RequireAuth>
  );
}
