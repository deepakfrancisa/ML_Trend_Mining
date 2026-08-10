"use client";

import { useMemo } from "react";
import { useParams } from "next/navigation";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState, EmptyState } from "@/components/ModulePage";
import { TopicRelationship } from "@/lib/types";

export default function RelationshipsPage() {
  const { id } = useParams();
  const { data, loading, error } = useApiData<TopicRelationship[]>(`/api/analysis/${id}/relationships/`);

  const grouped = useMemo(() => {
    if (!data) return new Map<string, { name: string; related: { name: string; sim: number }[] }>();
    const map = new Map<number, { name: string; related: { name: string; sim: number }[] }>();
    for (const r of data) {
      if (!map.has(r.topic_a)) map.set(r.topic_a, { name: r.topic_a_name, related: [] });
      if (!map.has(r.topic_b)) map.set(r.topic_b, { name: r.topic_b_name, related: [] });
      map.get(r.topic_a)!.related.push({ name: r.topic_b_name, sim: r.similarity });
      map.get(r.topic_b)!.related.push({ name: r.topic_a_name, sim: r.similarity });
    }
    for (const v of map.values()) {
      v.related.sort((a, b) => b.sim - a.sim);
    }
    return map;
  }, [data]);

  const topGroups = Array.from(grouped.values())
    .sort((a, b) => (b.related[0]?.sim ?? 0) - (a.related[0]?.sim ?? 0))
    .slice(0, 12);

  return (
    <div>
      <PageHeader title="Topic Relationships" subtitle="Semantic similarity between discovered topics, computed from the dataset." />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && data.length === 0 && <EmptyState message="Not enough topics to compute relationships." />}
      {data && data.length > 0 && (
        <div className="space-y-6">
          <div className="card p-5">
            <h2 className="mb-3 text-sm font-semibold text-slate-700">Strongest Topic Connections</h2>
            <div className="space-y-3">
              {topGroups.map((g) => (
                <div key={g.name} className="border-b border-slate-100 pb-3 last:border-0">
                  <p className="text-sm font-medium text-slate-800">{g.name}</p>
                  <div className="mt-1 flex flex-wrap gap-2">
                    {g.related.slice(0, 4).map((r, idx) => (
                      <span key={idx} className="rounded-full bg-slate-100 px-2.5 py-1 text-xs text-slate-600">
                        {r.name} <span className="text-brand-700">({(r.sim * 100).toFixed(0)}%)</span>
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase text-slate-400">
                  <th className="px-4 py-3">Topic A</th>
                  <th className="px-4 py-3">Topic B</th>
                  <th className="px-4 py-3">Similarity</th>
                </tr>
              </thead>
              <tbody>
                {data.slice(0, 30).map((r) => (
                  <tr key={r.id} className="border-b border-slate-100 last:border-0">
                    <td className="px-4 py-3">{r.topic_a_name}</td>
                    <td className="px-4 py-3">{r.topic_b_name}</td>
                    <td className="px-4 py-3">{(r.similarity * 100).toFixed(1)}%</td>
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
