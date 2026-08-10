"use client";

import { useMemo, useState } from "react";
import { useParams } from "next/navigation";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api, { apiErrorMessage } from "@/lib/api";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";
import { Topic } from "@/lib/types";

interface ExplainabilityResp {
  explainability_insights: Record<
    string,
    { sample_paper: string; confidence: number; top_keywords: { keyword: string; contribution: number }[] }
  >;
  topics: { id: number; topic_name: string }[];
}

interface DocExplanation {
  title: string;
  assigned_topic: string;
  confidence: number | null;
  shap_keywords: { keyword: string; contribution: number }[];
  lime_keywords: { keyword: string; weight: number }[];
}

export default function ExplainableAIPage() {
  const { id } = useParams();
  const { data, loading, error } = useApiData<ExplainabilityResp>(`/api/analysis/${id}/explainable-ai/`);
  const { data: topicsWithDocs } = useApiData<Topic[]>(`/api/analysis/${id}/keywords/`);

  const [selectedTitle, setSelectedTitle] = useState("");
  const [explanation, setExplanation] = useState<DocExplanation | null>(null);
  const [explaining, setExplaining] = useState(false);
  const [explainError, setExplainError] = useState<string | null>(null);

  const docOptions = useMemo(() => {
    if (!topicsWithDocs) return [];
    return topicsWithDocs.flatMap((t) => t.representative_docs.map((d) => d.title)).slice(0, 60);
  }, [topicsWithDocs]);

  async function runExplain() {
    if (!selectedTitle) return;
    setExplaining(true);
    setExplainError(null);
    setExplanation(null);
    try {
      const resp = await api.get<DocExplanation>(`/api/analysis/${id}/explainable-ai/document/`, {
        params: { title: selectedTitle },
      });
      setExplanation(resp.data);
    } catch (err) {
      setExplainError(apiErrorMessage(err, "Could not generate explanation."));
    } finally {
      setExplaining(false);
    }
  }

  const insightEntries = data ? Object.entries(data.explainability_insights) : [];

  return (
    <div>
      <PageHeader
        title="Explainable AI"
        subtitle="SHAP/LIME explanations of why papers were assigned to their topics, and which words drove that assignment."
      />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}

      {data && (
        <div className="space-y-6">
          <div className="card p-5">
            <h2 className="mb-3 text-sm font-semibold text-slate-700">Key Factors Behind Major Topics</h2>
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              {insightEntries.map(([topicName, insight]) => (
                <div key={topicName} className="border-b border-slate-100 pb-4 md:border-0 md:pb-0">
                  <p className="text-sm font-medium text-slate-800">{topicName}</p>
                  <p className="text-xs text-slate-400">
                    Example: {insight.sample_paper} (confidence {(insight.confidence * 100).toFixed(0)}%)
                  </p>
                  <ResponsiveContainer width="100%" height={160}>
                    <BarChart data={insight.top_keywords} layout="vertical" margin={{ left: 10, right: 10 }}>
                      <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                      <XAxis type="number" hide />
                      <YAxis type="category" dataKey="keyword" width={90} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="contribution" fill="#0e7c86" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ))}
            </div>
          </div>

          <div className="card p-5">
            <h2 className="text-sm font-semibold text-slate-700">Explain a Specific Paper</h2>
            <p className="mt-1 text-xs text-slate-400">
              Select a representative paper to see the words that drove its topic assignment (live SHAP + LIME).
            </p>
            <div className="mt-3 flex flex-col gap-2 sm:flex-row">
              <select className="input" value={selectedTitle} onChange={(e) => setSelectedTitle(e.target.value)}>
                <option value="">-- select a paper --</option>
                {docOptions.map((t, idx) => (
                  <option key={idx} value={t}>
                    {t}
                  </option>
                ))}
              </select>
              <button className="btn-primary shrink-0" onClick={runExplain} disabled={!selectedTitle || explaining}>
                {explaining ? "Explaining..." : "Explain"}
              </button>
            </div>

            {explainError && <p className="mt-3 text-sm text-rose-600">{explainError}</p>}

            {explanation && (
              <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
                <div>
                  <p className="text-xs font-medium text-slate-400">
                    Assigned Topic: <span className="text-slate-700">{explanation.assigned_topic}</span>
                    {explanation.confidence !== null && ` (${(explanation.confidence * 100).toFixed(0)}% confidence)`}
                  </p>
                  <p className="mt-2 text-xs font-semibold text-slate-500">SHAP Keywords</p>
                  <ResponsiveContainer width="100%" height={200}>
                    <BarChart data={explanation.shap_keywords} layout="vertical" margin={{ left: 10, right: 10 }}>
                      <XAxis type="number" hide />
                      <YAxis type="category" dataKey="keyword" width={90} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="contribution" fill="#1a3a5c" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <div>
                  <p className="text-xs font-semibold text-slate-500">LIME Keywords</p>
                  <ResponsiveContainer width="100%" height={200}>
                    <BarChart data={explanation.lime_keywords} layout="vertical" margin={{ left: 10, right: 10 }}>
                      <XAxis type="number" hide />
                      <YAxis type="category" dataKey="keyword" width={90} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="weight" fill="#c2410c" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
