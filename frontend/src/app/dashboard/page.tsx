"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import RequireAuth from "@/components/RequireAuth";
import TopNav from "@/components/TopNav";
import { GlobalSidebar } from "@/components/Sidebar";
import { useAuth } from "@/lib/AuthContext";
import api from "@/lib/api";
import { Analysis, Dataset } from "@/lib/types";

const DESIGNATION_LABELS: Record<string, string> = {
  student: "Student",
  scholar: "Scholar",
  assistant_professor: "Assistant Professor",
  associate_professor: "Associate Professor",
  dean: "Dean",
  hod: "Head of the Department",
};

function StatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    completed: "bg-emerald-100 text-emerald-700",
    processing: "bg-amber-100 text-amber-700",
    queued: "bg-slate-100 text-slate-600",
    failed: "bg-rose-100 text-rose-700",
  };
  return <span className={`badge ${styles[status] ?? "bg-slate-100 text-slate-600"}`}>{status}</span>;
}

function DashboardContent() {
  const { user } = useAuth();
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get<Dataset[]>("/api/datasets/"), api.get<Analysis[]>("/api/analysis/")])
      .then(([dsResp, anResp]) => {
        setDatasets(Array.isArray(dsResp.data) ? dsResp.data : (dsResp.data as any).results ?? []);
        setAnalyses(Array.isArray(anResp.data) ? anResp.data : (anResp.data as any).results ?? []);
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="flex min-h-screen flex-col">
      <TopNav />
      <div className="flex flex-1">
        <GlobalSidebar />
        <main className="flex-1 p-6">
          <h1 className="text-xl font-semibold text-slate-900">Dashboard</h1>
          <p className="mt-1 text-sm text-slate-500">Overview of your profile, datasets, and analyses.</p>

          <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="card p-5 lg:col-span-1">
              <h2 className="text-sm font-semibold text-slate-500">Profile</h2>
              <div className="mt-3 space-y-2 text-sm">
                <p><span className="text-slate-500">Name:</span> {user?.name}</p>
                <p>
                  <span className="text-slate-500">Designation:</span>{" "}
                  {user?.designation ? DESIGNATION_LABELS[user.designation] : "-"}
                </p>
                <p><span className="text-slate-500">Institution:</span> {user?.institution}</p>
                <p><span className="text-slate-500">Email:</span> {user?.email}</p>
              </div>
            </div>

            <div className="card p-5 lg:col-span-2">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-500">Dataset Upload</h2>
                <Link href="/dataset" className="btn-primary text-xs">
                  Upload Dataset
                </Link>
              </div>
              <p className="mt-2 text-sm text-slate-500">
                Accepted format: <code>.csv</code> · Max size: 100 MB
              </p>
              <div className="mt-4 grid grid-cols-3 gap-3 text-center">
                <div className="rounded-lg bg-slate-50 p-3">
                  <p className="text-lg font-semibold text-brand-800">{datasets.length}</p>
                  <p className="text-xs text-slate-500">Datasets</p>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <p className="text-lg font-semibold text-brand-800">{analyses.length}</p>
                  <p className="text-xs text-slate-500">Analyses</p>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <p className="text-lg font-semibold text-brand-800">
                    {analyses.filter((a) => a.status === "completed").length}
                  </p>
                  <p className="text-xs text-slate-500">Completed</p>
                </div>
              </div>
            </div>
          </div>

          <div className="card mt-6 p-5">
            <h2 className="text-sm font-semibold text-slate-500">Recent Analyses</h2>
            {loading ? (
              <p className="mt-3 text-sm text-slate-400">Loading...</p>
            ) : analyses.length === 0 ? (
              <p className="mt-3 text-sm text-slate-400">
                No analyses yet. Upload a dataset to get started.
              </p>
            ) : (
              <div className="mt-3 overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-left text-xs uppercase text-slate-400">
                      <th className="py-2">Code</th>
                      <th>Dataset</th>
                      <th>Status</th>
                      <th>Topics</th>
                      <th>Created</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {analyses.map((a) => (
                      <tr key={a.id} className="border-b border-slate-100">
                        <td className="py-2 font-medium">{a.code}</td>
                        <td>{a.dataset_filename}</td>
                        <td><StatusBadge status={a.status} /></td>
                        <td>{a.total_topics || "-"}</td>
                        <td>{new Date(a.created_at).toLocaleDateString()}</td>
                        <td>
                          <Link
                            href={
                              a.status === "completed"
                                ? `/analysis/${a.id}/summary`
                                : `/analysis/${a.id}/status`
                            }
                            className="text-brand-700 hover:underline"
                          >
                            View
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <RequireAuth>
      <DashboardContent />
    </RequireAuth>
  );
}
