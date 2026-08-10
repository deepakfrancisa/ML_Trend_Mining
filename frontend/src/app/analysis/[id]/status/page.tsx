"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import api from "@/lib/api";

const STAGES = [
  { key: "dataset_uploaded", label: "Dataset Uploaded" },
  { key: "preprocessing", label: "Preprocessing" },
  { key: "embedding", label: "Embedding Generation" },
  { key: "topic_modeling", label: "BERTopic Analysis" },
  { key: "topic_extraction", label: "Topic Extraction" },
  { key: "trend_analysis", label: "Trend Analysis" },
  { key: "explainable_ai", label: "Explainable AI" },
  { key: "summary_generation", label: "Summary Generation" },
  { key: "done", label: "Done" },
];

interface StatusResp {
  status: string;
  stage: string;
  error_message: string | null;
  code: string;
}

export default function AnalysisStatusPage() {
  const params = useParams();
  const analysisId = Number(params.id);
  const [status, setStatus] = useState<StatusResp | null>(null);

  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout>;

    async function poll() {
      try {
        const resp = await api.get<StatusResp>(`/api/analysis/${analysisId}/status/`);
        if (!active) return;
        setStatus(resp.data);
        if (resp.data.status === "processing" || resp.data.status === "queued") {
          timer = setTimeout(poll, 3000);
        }
      } catch {
        if (active) timer = setTimeout(poll, 5000);
      }
    }
    poll();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [analysisId]);

  const currentIndex = status ? STAGES.findIndex((s) => s.key === status.stage) : -1;
  const failed = status?.status === "failed";
  const completed = status?.status === "completed";

  return (
    <div className="mx-auto max-w-2xl">
      <h1 className="text-xl font-semibold text-slate-900">Analysis Progress</h1>
      <p className="mt-1 text-sm text-slate-500">{status?.code}</p>

      <div className="card mt-6 p-6">
        <ol className="space-y-3">
          {STAGES.map((stage, idx) => {
            const done = currentIndex > idx || completed;
            const active = currentIndex === idx && !completed;
            return (
              <li key={stage.key} className="flex items-center gap-3">
                <span
                  className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-semibold ${
                    failed && active
                      ? "bg-rose-500 text-white"
                      : done
                      ? "bg-emerald-500 text-white"
                      : active
                      ? "bg-amber-400 text-white animate-pulse"
                      : "bg-slate-200 text-slate-400"
                  }`}
                >
                  {done ? "✓" : idx + 1}
                </span>
                <span className={done || active ? "text-slate-800" : "text-slate-400"}>{stage.label}</span>
              </li>
            );
          })}
        </ol>

        <div className="mt-6 border-t border-slate-200 pt-4">
          <p className="text-sm font-medium">
            Overall Status:{" "}
            <span
              className={
                failed ? "text-rose-600" : completed ? "text-emerald-600" : "text-amber-600"
              }
            >
              {status?.status ?? "loading..."}
            </span>
          </p>
          {failed && <p className="mt-2 text-sm text-rose-600">{status?.error_message}</p>}
          {completed && (
            <Link href={`/analysis/${analysisId}/summary`} className="btn-primary mt-4 inline-flex">
              View Results
            </Link>
          )}
          {failed && (
            <Link href="/dataset" className="btn-secondary mt-4 inline-flex">
              Back to Datasets
            </Link>
          )}
        </div>
      </div>
    </div>
  );
}
