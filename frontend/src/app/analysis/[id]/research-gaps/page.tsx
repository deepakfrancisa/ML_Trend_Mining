"use client";

import { useParams } from "next/navigation";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState, EmptyState } from "@/components/ModulePage";
import { ResearchGap } from "@/lib/types";

export default function ResearchGapsPage() {
  const { id } = useParams();
  const { data, loading, error } = useApiData<ResearchGap[]>(`/api/analysis/${id}/research-gaps/`);

  return (
    <div>
      <PageHeader
        title="Research Gaps"
        subtitle="Data-driven research opportunities identified from low-overlap topic pairs — not guaranteed gaps."
      />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && data.length === 0 && (
        <EmptyState message="No strong candidate research gaps were found in this dataset (topics may be too closely related, or there aren't enough less-covered/emerging topic pairs)." />
      )}
      {data && data.length > 0 && (
        <div className="space-y-4">
          {data.map((g) => (
            <div key={g.id} className="card p-5">
              <div className="flex flex-wrap items-center gap-2 text-sm">
                <span className="badge bg-brand-100 text-brand-800">{g.topic_a_name}</span>
                {g.topic_b_name && (
                  <>
                    <span className="text-slate-400">×</span>
                    <span className="badge bg-accent-500/10 text-accent-600">{g.topic_b_name}</span>
                  </>
                )}
                <span className="badge bg-slate-100 text-slate-600">Overlap: {g.overlap_level}</span>
                <span className="badge bg-emerald-100 text-emerald-700">Trend: {g.recent_trend}</span>
              </div>
              <p className="mt-3 text-sm text-slate-700">
                <span className="font-medium">Potential direction: </span>
                {g.potential_direction}
              </p>
              <p className="mt-2 text-xs text-slate-400">
                Evidence: {JSON.stringify(g.evidence)}
              </p>
              <p className="mt-2 text-xs italic text-amber-700">
                Data-driven research opportunity — not a guaranteed research gap.
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
