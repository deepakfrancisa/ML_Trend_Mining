"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import RequireAuth from "@/components/RequireAuth";
import TopNav from "@/components/TopNav";
import { GlobalSidebar } from "@/components/Sidebar";
import api, { apiErrorMessage } from "@/lib/api";
import { useToast } from "@/components/Toast";
import { Dataset } from "@/lib/types";

const MAX_FILE_MB = 100;

function ValidationReport({ dataset }: { dataset: Dataset }) {
  const isValid = dataset.validation_status === "valid";
  const needsMapping = dataset.validation_status === "needs_mapping";
  return (
    <div className="mt-4 rounded-lg border border-slate-200 p-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-700">Dataset Validation</h3>
        <span
          className={`badge ${
            isValid
              ? "bg-emerald-100 text-emerald-700"
              : needsMapping
              ? "bg-amber-100 text-amber-700"
              : "bg-rose-100 text-rose-700"
          }`}
        >
          {dataset.validation_status.replace("_", " ")}
        </span>
      </div>
      <dl className="mt-3 grid grid-cols-2 gap-2 text-sm sm:grid-cols-3">
        <div><dt className="text-slate-400">Total Papers</dt><dd>{dataset.total_records}</dd></div>
        <div><dt className="text-slate-400">Valid Records</dt><dd>{dataset.valid_records}</dd></div>
        <div><dt className="text-slate-400">Duplicate Records</dt><dd>{dataset.duplicate_records}</dd></div>
        <div><dt className="text-slate-400">Missing Abstracts</dt><dd>{dataset.missing_abstracts}</dd></div>
        <div><dt className="text-slate-400">Missing Years</dt><dd>{dataset.missing_years}</dd></div>
        <div><dt className="text-slate-400">Encoding</dt><dd>{dataset.encoding_used ?? "-"}</dd></div>
      </dl>
      {dataset.validation_errors.length > 0 && (
        <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-amber-700">
          {dataset.validation_errors.map((e, i) => (
            <li key={i}>{e}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

function ColumnMappingForm({
  dataset,
  onMapped,
}: {
  dataset: Dataset;
  onMapped: (d: Dataset) => void;
}) {
  const [mapping, setMapping] = useState({
    title_column: dataset.title_column ?? "",
    abstract_column: dataset.abstract_column ?? "",
    year_column: dataset.year_column ?? "",
    author_column: dataset.author_column ?? "",
    category_column: dataset.category_column ?? "",
  });
  const [saving, setSaving] = useState(false);
  const { show } = useToast();

  async function submit() {
    setSaving(true);
    try {
      const resp = await api.post<Dataset>(`/api/datasets/${dataset.id}/column-mapping/`, mapping);
      onMapped(resp.data);
      show("Column mapping saved.", "success");
    } catch (err) {
      show(apiErrorMessage(err), "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-4">
      <h3 className="text-sm font-semibold text-amber-800">Map Your Columns</h3>
      <p className="mt-1 text-xs text-amber-700">
        We couldn&apos;t automatically detect the text columns. Select them from your dataset&apos;s columns.
      </p>
      <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
        {(Object.keys(mapping) as (keyof typeof mapping)[]).map((key) => (
          <div key={key}>
            <label className="label text-xs capitalize">{key.replace("_column", "").replace("_", " ")}</label>
            <select
              className="input"
              value={mapping[key]}
              onChange={(e) => setMapping((m) => ({ ...m, [key]: e.target.value }))}
            >
              <option value="">-- none --</option>
              {dataset.available_columns.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
        ))}
      </div>
      <button className="btn-primary mt-4" onClick={submit} disabled={saving}>
        {saving ? "Validating..." : "Save Mapping & Validate"}
      </button>
    </div>
  );
}

function DatasetContent() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [starting, setStarting] = useState<number | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { show } = useToast();
  const router = useRouter();

  const loadDatasets = useCallback(async () => {
    const resp = await api.get<Dataset[]>("/api/datasets/");
    setDatasets(Array.isArray(resp.data) ? resp.data : (resp.data as any).results ?? []);
    setLoading(false);
  }, []);

  useEffect(() => {
    loadDatasets();
  }, [loadDatasets]);

  async function handleFile(file: File) {
    if (!file.name.toLowerCase().endsWith(".csv")) {
      show("Only .csv files are accepted.", "error");
      return;
    }
    if (file.size > MAX_FILE_MB * 1024 * 1024) {
      show(`File exceeds the ${MAX_FILE_MB}MB limit.`, "error");
      return;
    }
    const formData = new FormData();
    formData.append("file", file);
    setUploading(true);
    setProgress(0);
    try {
      await api.post("/api/datasets/upload/", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (evt.total) setProgress(Math.round((evt.loaded / evt.total) * 100));
        },
      });
      show("Dataset uploaded.", "success");
      await loadDatasets();
    } catch (err) {
      show(apiErrorMessage(err, "Upload failed."), "error");
    } finally {
      setUploading(false);
    }
  }

  async function startAnalysis(datasetId: number) {
    setStarting(datasetId);
    try {
      const resp = await api.post("/api/analysis/start/", { dataset_id: datasetId });
      show("Analysis started.", "success");
      router.push(`/analysis/${resp.data.id}/status`);
    } catch (err) {
      show(apiErrorMessage(err, "Could not start analysis."), "error");
    } finally {
      setStarting(null);
    }
  }

  function updateDataset(updated: Dataset) {
    setDatasets((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
  }

  return (
    <div className="flex min-h-screen flex-col">
      <TopNav />
      <div className="flex flex-1">
        <GlobalSidebar />
        <main className="flex-1 p-6">
          <h1 className="text-xl font-semibold text-slate-900">Datasets</h1>
          <p className="mt-1 text-sm text-slate-500">Upload a research-paper CSV dataset to begin analysis.</p>

          <div
            className="card mt-6 border-2 border-dashed border-slate-300 p-8 text-center"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              const file = e.dataTransfer.files?.[0];
              if (file) handleFile(file);
            }}
          >
            <p className="text-sm text-slate-600">Drag and drop a .csv file here, or</p>
            <button className="btn-primary mt-3" onClick={() => fileInputRef.current?.click()} disabled={uploading}>
              {uploading ? `Uploading... ${progress}%` : "Upload Dataset"}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) handleFile(file);
                e.target.value = "";
              }}
            />
            <p className="mt-2 text-xs text-slate-400">Accepted format: .csv &middot; Max size: {MAX_FILE_MB}MB</p>
          </div>

          <div className="mt-8 space-y-6">
            {loading ? (
              <p className="text-sm text-slate-400">Loading datasets...</p>
            ) : datasets.length === 0 ? (
              <p className="text-sm text-slate-400">No datasets uploaded yet.</p>
            ) : (
              datasets.map((d) => (
                <div key={d.id} className="card p-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h2 className="font-medium text-slate-900">
                        {d.filename} {d.is_demo && <span className="badge bg-brand-100 text-brand-700 ml-2">demo</span>}
                      </h2>
                      <p className="text-xs text-slate-400">
                        {(d.file_size / 1024 / 1024).toFixed(2)} MB · Uploaded{" "}
                        {new Date(d.upload_date).toLocaleString()}
                      </p>
                    </div>
                    {d.validation_status === "valid" && (
                      <button
                        className="btn-primary"
                        onClick={() => startAnalysis(d.id)}
                        disabled={starting === d.id}
                      >
                        {starting === d.id ? "Starting..." : "Start Research Analysis"}
                      </button>
                    )}
                  </div>

                  {d.validation_status === "needs_mapping" ? (
                    <ColumnMappingForm dataset={d} onMapped={updateDataset} />
                  ) : (
                    <ValidationReport dataset={d} />
                  )}
                </div>
              ))
            )}
          </div>
        </main>
      </div>
    </div>
  );
}

export default function DatasetPage() {
  return (
    <RequireAuth>
      <DatasetContent />
    </RequireAuth>
  );
}
