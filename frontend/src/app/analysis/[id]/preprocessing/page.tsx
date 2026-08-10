"use client";

import { useParams } from "next/navigation";
import { useApiData } from "@/lib/useApiData";
import { PageHeader, LoadingState, ErrorState } from "@/components/ModulePage";

interface PreprocessingData {
  total_records: number;
  valid_records: number;
  duplicate_records: number;
  missing_abstracts: number;
  missing_titles: number;
  missing_years: number;
  final_documents_used: number;
  outliers_reassigned: number;
  samples: { original: string; processed: string }[];
}

function Stat({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="rounded-lg bg-slate-50 p-3 text-center">
      <p className="text-lg font-semibold text-brand-800">{value}</p>
      <p className="text-xs text-slate-500">{label}</p>
    </div>
  );
}

export default function PreprocessingPage() {
  const { id } = useParams();
  const { data, loading, error } = useApiData<PreprocessingData>(`/api/analysis/${id}/preprocessing/`);

  return (
    <div>
      <PageHeader
        title="Data Preprocessing"
        subtitle="Cleaning, tokenization, and normalization applied before topic modeling."
      />
      {loading && <LoadingState />}
      {error && <ErrorState message={error} />}
      {data && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <Stat label="Total Records" value={data.total_records} />
            <Stat label="Duplicate Records" value={data.duplicate_records} />
            <Stat label="Missing Values" value={data.missing_abstracts + data.missing_years} />
            <Stat label="Documents Used" value={data.final_documents_used} />
          </div>

          <div className="card p-5">
            <h2 className="text-sm font-semibold text-slate-700">Before / After Examples</h2>
            <div className="mt-4 space-y-4">
              {data.samples.map((s, idx) => (
                <div key={idx} className="grid grid-cols-1 gap-3 border-b border-slate-100 pb-4 last:border-0 md:grid-cols-2">
                  <div>
                    <p className="text-xs font-medium text-slate-400">Original</p>
                    <p className="mt-1 text-sm text-slate-700">{s.original}</p>
                  </div>
                  <div>
                    <p className="text-xs font-medium text-slate-400">Processed</p>
                    <p className="mt-1 font-mono text-sm text-brand-800">{s.processed}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
