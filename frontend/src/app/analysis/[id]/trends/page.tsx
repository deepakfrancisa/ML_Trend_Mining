"use client";

import { useMemo } from "react";
import { useParams } from "next/navigation";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState, TrendBadge } from "@/components/ModulePage";

interface TrendTopic {
  topic_id: number;
  topic_name: string;
  trend_classification: string;
  growth: number;
  points: { year: number; document_count: number; percentage: number }[];
}

interface TrendsResp {
  year_min: number | null;
  year_max: number | null;
  topics: TrendTopic[];
}

const LINE_COLORS = ["#1a3a5c", "#0e7c86", "#c2410c", "#7c3aed", "#059669", "#be123c"];

export default function TrendsPage() {
  const { id } = useParams();
  const { data, loading, error } = useApiData<TrendsResp>(`/api/analysis/${id}/trends/`);

  const top = data?.topics.slice(0, 6) ?? [];

  const chartData = useMemo(() => {
    if (!data || !data.year_min || !data.year_max) return [];
    const rows: Record<string, number | string>[] = [];
    for (let y = data.year_min; y <= data.year_max; y++) {
      const row: Record<string, number | string> = { year: y };
      top.forEach((t) => {
        const point = t.points.find((p) => p.year === y);
        row[t.topic_name] = point?.document_count ?? 0;
      });
      rows.push(row);
    }
    return rows;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data]);

  return (
    <div>
      <PageHeader title="Topic Trends" subtitle="How topic prevalence changes year over year." />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && (
        <div className="space-y-6">
          <div className="card p-5">
            <h2 className="mb-3 text-sm font-semibold text-slate-700">Top 6 Topics Over Time</h2>
            <ResponsiveContainer width="100%" height={360}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="year" />
                <YAxis />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                {top.map((t, idx) => (
                  <Line
                    key={t.topic_id}
                    type="monotone"
                    dataKey={t.topic_name}
                    stroke={LINE_COLORS[idx % LINE_COLORS.length]}
                    strokeWidth={2}
                    dot={{ r: 3 }}
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase text-slate-400">
                  <th className="px-4 py-3">Topic</th>
                  <th className="px-4 py-3">Trend</th>
                  <th className="px-4 py-3">Growth (first → last year)</th>
                </tr>
              </thead>
              <tbody>
                {data.topics.map((t) => (
                  <tr key={t.topic_id} className="border-b border-slate-100 last:border-0">
                    <td className="px-4 py-3 font-medium">{t.topic_name}</td>
                    <td className="px-4 py-3"><TrendBadge trend={t.trend_classification} /></td>
                    <td className="px-4 py-3">{t.growth > 0 ? `+${t.growth.toFixed(0)}` : t.growth.toFixed(0)}</td>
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
