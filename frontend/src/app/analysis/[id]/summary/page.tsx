"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import api, { apiErrorMessage } from "@/lib/api";
import { useApiData } from "@/lib/useApiData";
import { useAnalysis } from "@/lib/AnalysisContext";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";
import { useToast } from "@/components/Toast";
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

export default function SummaryPage() {
  const { id } = useParams();
  const { analysis } = useAnalysis();
  const { data, loading, error } = useApiData<Summary>(`/api/analysis/${id}/summary/`);
  const { show } = useToast();
  const [exporting, setExporting] = useState(false);

  async function exportPdf() {
    setExporting(true);
    try {
      const resp = await api.get(`/api/analysis/${id}/summary/pdf/`, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([resp.data], { type: "application/pdf" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = `${analysis?.code ?? "analysis"}-summary.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      show(apiErrorMessage(err, "Could not export PDF."), "error");
    } finally {
      setExporting(false);
    }
  }

  const overview = data?.dataset_overview as Record<string, string | number> | undefined;

  return (
    <div>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <PageHeader title="Summary" subtitle="A concise research intelligence report generated from all analysis modules." />
        <button className="btn-primary" onClick={exportPdf} disabled={exporting}>
          {exporting ? "Exporting..." : "Export Summary as PDF"}
        </button>
      </div>

      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}

      {data && (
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
      )}
    </div>
  );
}
