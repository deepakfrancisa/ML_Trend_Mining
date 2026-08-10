import { Topic } from "@/lib/types";
import { KeywordPills, TrendBadge, CoverageBadge } from "./ModulePage";

export default function TopicList({ topics, showOpportunity = false }: { topics: Topic[]; showOpportunity?: boolean }) {
  if (topics.length === 0) {
    return <div className="card p-8 text-center text-sm text-slate-400">No topics in this category.</div>;
  }
  return (
    <div className="space-y-4">
      {topics.map((t) => (
        <div key={t.id} className="card p-5">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <h3 className="font-medium text-slate-900">{t.topic_name}</h3>
              <p className="mt-0.5 text-xs text-slate-400">
                {t.document_count} papers · {t.percentage.toFixed(1)}%
                {t.first_year && t.last_year ? ` · ${t.first_year}–${t.last_year}` : ""}
              </p>
            </div>
            <div className="flex gap-2">
              <TrendBadge trend={t.trend_classification} />
              <CoverageBadge coverage={t.coverage_classification} />
            </div>
          </div>
          <div className="mt-3">
            <KeywordPills keywords={t.keywords.slice(0, 8).map((k) => k.keyword)} />
          </div>
          {t.growth !== 0 && (
            <p className="mt-2 text-xs text-slate-500">
              Growth: <span className={t.growth > 0 ? "text-emerald-600" : "text-rose-600"}>
                {t.growth > 0 ? `+${t.growth.toFixed(0)}` : t.growth.toFixed(0)} papers
              </span>
            </p>
          )}
          {showOpportunity && t.coverage_classification === "less_covered" && (
            <p className="mt-2 rounded-md bg-amber-50 px-3 py-2 text-xs text-amber-700">
              Less covered <b>in this dataset</b> — not a claim that this topic is globally under-researched.
            </p>
          )}
        </div>
      ))}
    </div>
  );
}
