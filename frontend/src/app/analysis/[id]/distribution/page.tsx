"use client";

import { useParams } from "next/navigation";
import {
  Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";

interface DistributionItem {
  topic_id: number;
  topic_name: string;
  document_count: number;
  percentage: number;
}

interface DistributionResp {
  total_documents: number;
  outlier_count: number;
  distribution: DistributionItem[];
}

const COLORS = ["#1a3a5c", "#2f7195", "#0e7c86", "#4d8fb0", "#7fb3cc", "#245a78", "#0b636b", "#b0d1e1"];

export default function DistributionPage() {
  const { id } = useParams();
  const { data, loading, error } = useApiData<DistributionResp>(`/api/analysis/${id}/distribution/`);

  const top10 = data?.distribution.slice(0, 10) ?? [];
  const pieData = data
    ? [
        ...top10.slice(0, 6),
        {
          topic_name: "Other",
          document_count: data.distribution.slice(6).reduce((s, t) => s + t.document_count, 0),
        },
      ].filter((d) => d.document_count > 0)
    : [];

  return (
    <div>
      <PageHeader title="Topic Distribution" subtitle="How research papers are distributed across discovered topics." />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="card p-5">
              <h2 className="mb-3 text-sm font-semibold text-slate-700">Top Topics by Paper Count</h2>
              <ResponsiveContainer width="100%" height={340}>
                <BarChart data={top10} layout="vertical" margin={{ left: 10, right: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                  <XAxis type="number" />
                  <YAxis type="category" dataKey="topic_name" width={140} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="document_count" fill="#1a3a5c" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="card p-5">
              <h2 className="mb-3 text-sm font-semibold text-slate-700">Share of Papers</h2>
              <ResponsiveContainer width="100%" height={340}>
                <PieChart>
                  <Pie data={pieData} dataKey="document_count" nameKey="topic_name" innerRadius={60} outerRadius={110}>
                    {pieData.map((_, idx) => (
                      <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase text-slate-400">
                  <th className="px-4 py-3">Rank</th>
                  <th className="px-4 py-3">Topic</th>
                  <th className="px-4 py-3">Papers</th>
                  <th className="px-4 py-3">Percentage</th>
                </tr>
              </thead>
              <tbody>
                {data.distribution.map((t, idx) => (
                  <tr key={t.topic_id} className="border-b border-slate-100 last:border-0">
                    <td className="px-4 py-3 text-slate-400">{idx + 1}</td>
                    <td className="px-4 py-3 font-medium">{t.topic_name}</td>
                    <td className="px-4 py-3">{t.document_count}</td>
                    <td className="px-4 py-3">{t.percentage.toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
