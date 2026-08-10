"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState, KeywordPills, TrendBadge, CoverageBadge } from "@/components/ModulePage";
import { TopicSummary } from "@/lib/types";

interface TopicsResp {
  total_topics: number;
  total_documents: number;
  outlier_count: number;
  topics: TopicSummary[];
}

export default function TopicModelingPage() {
  const { id } = useParams();
  const { data, loading, error } = useApiData<TopicsResp>(`/api/analysis/${id}/topics/`);

  return (
    <div>
      <PageHeader
        title="Topic Modeling"
        subtitle="Research topics discovered via BERTopic (Sentence-BERT embeddings + UMAP + HDBSCAN)."
      />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && (
        <>
          <div className="mb-4 flex gap-6 text-sm text-slate-600">
            <span><b>{data.total_topics}</b> topics discovered</span>
            <span><b>{data.total_documents}</b> documents</span>
            <span><b>{data.outlier_count}</b> outliers reassigned</span>
          </div>
          <div className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase text-slate-400">
                  <th className="px-4 py-3">Topic</th>
                  <th className="px-4 py-3">Documents</th>
                  <th className="px-4 py-3">Trend</th>
                  <th className="px-4 py-3">Coverage</th>
                  <th className="px-4 py-3">Keywords</th>
                </tr>
              </thead>
              <tbody>
                {data.topics.map((t) => (
                  <tr key={t.id} className="border-b border-slate-100 last:border-0">
                    <td className="px-4 py-3">
                      <Link
                        href={`/analysis/${id}/keywords?topic=${t.id}`}
                        className="font-medium text-brand-800 hover:underline"
                      >
                        {t.topic_name}
                      </Link>
                    </td>
                    <td className="px-4 py-3">
                      {t.document_count} <span className="text-slate-400">({t.percentage.toFixed(1)}%)</span>
                    </td>
                    <td className="px-4 py-3"><TrendBadge trend={t.trend_classification} /></td>
                    <td className="px-4 py-3"><CoverageBadge coverage={t.coverage_classification} /></td>
                    <td className="px-4 py-3"><KeywordPills keywords={t.top_keywords} /></td>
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
