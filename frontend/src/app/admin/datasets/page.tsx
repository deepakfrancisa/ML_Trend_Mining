"use client";

import RequireAuth from "@/components/RequireAuth";
import AdminShell from "@/components/AdminShell";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";

interface AdminDataset {
  id: number;
  owner_email: string;
  owner_name: string;
  filename: string;
  file_size: number;
  total_records: number;
  valid_records: number;
  validation_status: string;
  is_demo: boolean;
  upload_date: string;
}

function DatasetsContent() {
  const { data, loading, error } = useApiData<AdminDataset[]>("/api/admin/datasets/");

  return (
    <div>
      <PageHeader title="Dataset Monitoring" subtitle="All datasets uploaded across the platform." />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && (
        <div className="card overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase text-slate-400">
                <th className="px-4 py-3">Filename</th>
                <th className="px-4 py-3">Owner</th>
                <th className="px-4 py-3">Size</th>
                <th className="px-4 py-3">Records</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Uploaded</th>
              </tr>
            </thead>
            <tbody>
              {data.map((d) => (
                <tr key={d.id} className="border-b border-slate-100 last:border-0">
                  <td className="px-4 py-3 font-medium">
                    {d.filename} {d.is_demo && <span className="badge bg-brand-100 text-brand-700 ml-1">demo</span>}
                  </td>
                  <td className="px-4 py-3">{d.owner_name} ({d.owner_email})</td>
                  <td className="px-4 py-3">{(d.file_size / 1024 / 1024).toFixed(2)} MB</td>
                  <td className="px-4 py-3">{d.valid_records}/{d.total_records}</td>
                  <td className="px-4 py-3">{d.validation_status}</td>
                  <td className="px-4 py-3">{new Date(d.upload_date).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default function AdminDatasetsPage() {
  return (
    <RequireAuth adminOnly>
      <AdminShell>
        <DatasetsContent />
      </AdminShell>
    </RequireAuth>
  );
}
