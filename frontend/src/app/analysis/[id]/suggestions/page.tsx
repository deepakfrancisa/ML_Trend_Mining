"use client";

import { useParams } from "next/navigation";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState, EmptyState, KeywordPills } from "@/components/ModulePage";
import { ResearchSuggestion } from "@/lib/types";

export default function SuggestionsPage() {
  const { id } = useParams();
  const { data, loading, error } = useApiData<ResearchSuggestion[]>(`/api/analysis/${id}/suggestions/`);

  return (
    <div>
      <PageHeader title="Research Suggestions" subtitle="Possible research directions derived from this analysis." />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && data.length === 0 && <EmptyState message="No suggestions could be generated for this dataset." />}
      {data && data.length > 0 && (
        <div className="space-y-4">
          {data.map((s) => (
            <div key={s.id} className="card p-5">
              <h3 className="font-medium text-slate-900">{s.title}</h3>
              <p className="mt-2 text-sm text-slate-700">{s.description}</p>
              {s.research_question && (
                <p className="mt-2 text-sm text-slate-600">
                  <span className="font-medium">Research question: </span>
                  {s.research_question}
                </p>
              )}
              {s.supporting_topics.length > 0 && (
                <p className="mt-2 text-xs text-slate-400">Supporting topics: {s.supporting_topics.join(", ")}</p>
              )}
              {s.keywords.length > 0 && (
                <div className="mt-2">
                  <KeywordPills keywords={s.keywords} />
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
