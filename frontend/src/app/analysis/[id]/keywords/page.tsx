"use client";

import { Suspense, useEffect, useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";
import { Topic } from "@/lib/types";

function KeywordsPageContent() {
  const { id } = useParams();
  const router = useRouter();
  const searchParams = useSearchParams();
  const { data, loading, error } = useApiData<Topic[]>(`/api/analysis/${id}/keywords/`);
  const [selectedId, setSelectedId] = useState<number | null>(null);

  useEffect(() => {
    const topicParam = searchParams.get("topic");
    if (topicParam) setSelectedId(Number(topicParam));
    else if (data && data.length > 0 && selectedId === null) setSelectedId(data[0].id);
  }, [searchParams, data, selectedId]);

  const selected = data?.find((t) => t.id === selectedId) ?? data?.[0];
  const chartData = selected?.keywords.map((k) => ({ keyword: k.keyword, weight: Number(k.weight.toFixed(4)) })) ?? [];

  return (
    <div>
      <PageHeader title="Topic Keywords" subtitle="Top keywords and representative papers for each topic." />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
          <div className="card lg:col-span-1">
            <div className="max-h-[600px] overflow-y-auto p-2">
              {data.map((t) => (
                <button
                  key={t.id}
                  onClick={() => {
                    setSelectedId(t.id);
                    router.replace(`/analysis/${id}/keywords?topic=${t.id}`);
                  }}
                  className={`block w-full rounded-lg px-3 py-2 text-left text-sm ${
                    selected?.id === t.id ? "bg-brand-800 text-white" : "text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  {t.topic_name}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-6 lg:col-span-3">
            {selected && (
              <>
                <div className="card p-5">
                  <h2 className="text-sm font-semibold text-slate-700">{selected.topic_name}</h2>
                  <p className="mt-1 text-xs text-slate-400">
                    {selected.document_count} papers · {selected.percentage.toFixed(1)}%
                  </p>
                  <ResponsiveContainer width="100%" height={280}>
                    <BarChart data={chartData} layout="vertical" margin={{ left: 20, right: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                      <XAxis type="number" />
                      <YAxis type="category" dataKey="keyword" width={100} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar dataKey="weight" fill="#0e7c86" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>

                <div className="card p-5">
                  <h2 className="text-sm font-semibold text-slate-700">Representative Documents</h2>
                  <ul className="mt-3 space-y-2 text-sm">
                    {selected.representative_docs.map((doc, idx) => (
                      <li key={idx} className="border-b border-slate-100 pb-2 last:border-0">
                        {doc.title} {doc.year && <span className="text-slate-400">({doc.year})</span>}
                      </li>
                    ))}
                  </ul>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default function KeywordsPage() {
  return (
    <Suspense fallback={<LoadingState />}>
      <KeywordsPageContent />
    </Suspense>
  );
}
