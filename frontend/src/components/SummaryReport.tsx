import { Summary } from "@/lib/types";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="card p-5">
      <h2 className="mb-3 text-sm font-semibold text-slate-700">{title}</h2>
      {children}
    </div>
  );
}

function List({ items }: { items?: string[] }) {
  if (!items || items.length === 0) return <p className="text-sm text-slate-400">None identified.</p>;
  return (
    <ul className="list-disc space-y-1 pl-5 text-sm text-slate-700">
      {items.map((i, idx) => (
        <li key={idx}>{i}</li>
      ))}
    </ul>
  );
}

export function SummaryReport({ data }: { data: Summary }) {
  const overview = data.dataset_overview as Record<string, string | number> | undefined;

  return (
    <div className="space-y-6">
      <Section title="Dataset Overview">
        <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-3">
          {overview &&
            Object.entries(overview).map(([k, v]) => (
              <div key={k}>
                <dt className="text-slate-400">{k.replace(/_/g, " ")}</dt>
                <dd className="font-medium text-slate-800">{String(v)}</dd>
              </div>
            ))}
        </dl>
      </Section>

      <Section title="Major Findings">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <p className="mb-1 text-xs font-semibold uppercase text-slate-400">Most Covered</p>
            <List items={data.major_findings.most_covered_topics} />
          </div>
          <div>
            <p className="mb-1 text-xs font-semibold uppercase text-slate-400">Less Covered</p>
            <List items={data.major_findings.less_covered_topics} />
          </div>
          <div>
            <p className="mb-1 text-xs font-semibold uppercase text-slate-400">Emerging</p>
            <List items={data.major_findings.emerging_topics} />
          </div>
        </div>
        {data.major_findings.major_trends && (
          <p className="mt-3 text-sm text-slate-700">{data.major_findings.major_trends}</p>
        )}
        {typeof data.major_findings.topic_classifier_accuracy === "number" && (
          <p className="mt-2 text-sm text-slate-700">
            Topic classifier accuracy (held-out test set):{" "}
            <span className="font-semibold">
              {(data.major_findings.topic_classifier_accuracy * 100).toFixed(1)}%
            </span>
          </p>
        )}
      </Section>

      <Section title="Topic Insights">
        <p className="mb-2 text-xs font-semibold uppercase text-slate-400">Important Research Areas</p>
        <List items={data.topic_insights.important_research_areas} />
        {data.topic_insights.topic_relationships_summary && (
          <p className="mt-3 text-sm text-slate-700">{data.topic_insights.topic_relationships_summary}</p>
        )}
      </Section>

      <Section title="Explainability Insights">
        {Object.keys(data.explainability_insights).length === 0 ? (
          <p className="text-sm text-slate-400">No explainability insights available.</p>
        ) : (
          <div className="space-y-2 text-sm">
            {Object.entries(data.explainability_insights).map(([topic, insight]) => (
              <p key={topic}>
                <span className="font-medium">{topic}:</span>{" "}
                {insight.top_keywords.map((k) => k.keyword).join(", ")}
              </p>
            ))}
          </div>
        )}
      </Section>

      <Section title="Research Opportunities">
        <List items={data.research_opportunities} />
      </Section>

      <Section title="Recommended Research Directions">
        <List items={data.recommended_directions} />
      </Section>
    </div>
  );
}
