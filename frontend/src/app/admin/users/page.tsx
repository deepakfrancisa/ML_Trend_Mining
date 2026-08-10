"use client";

import RequireAuth from "@/components/RequireAuth";
import AdminShell from "@/components/AdminShell";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";

interface AdminUser {
  id: number;
  name: string;
  designation: string;
  institution: string;
  email: string;
  created_at: string;
  dataset_count: number;
  analysis_count: number;
}

function UsersContent() {
  const { data, loading, error } = useApiData<AdminUser[]>("/api/admin/users/");

  return (
    <div>
      <PageHeader title="Users" subtitle="All registered researchers. Passwords are never exposed." />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && (
        <div className="card overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase text-slate-400">
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Designation</th>
                <th className="px-4 py-3">Institution</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Datasets</th>
                <th className="px-4 py-3">Analyses</th>
                <th className="px-4 py-3">Registered</th>
              </tr>
            </thead>
            <tbody>
              {data.map((u) => (
                <tr key={u.id} className="border-b border-slate-100 last:border-0">
                  <td className="px-4 py-3 font-medium">{u.name}</td>
                  <td className="px-4 py-3 capitalize">{u.designation.replace(/_/g, " ")}</td>
                  <td className="px-4 py-3">{u.institution}</td>
                  <td className="px-4 py-3">{u.email}</td>
                  <td className="px-4 py-3">{u.dataset_count}</td>
                  <td className="px-4 py-3">{u.analysis_count}</td>
                  <td className="px-4 py-3">{new Date(u.created_at).toLocaleDateString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default function AdminUsersPage() {
  return (
    <RequireAuth adminOnly>
      <AdminShell>
        <UsersContent />
      </AdminShell>
    </RequireAuth>
  );
}
