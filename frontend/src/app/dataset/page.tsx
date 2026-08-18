"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import RequireAuth from "@/components/RequireAuth";
import TopNav from "@/components/TopNav";
import { GlobalSidebar } from "@/components/Sidebar";
import api, { apiErrorMessage } from "@/lib/api";
import { useToast } from "@/components/Toast";
import { Dataset } from "@/lib/types";
import { ArxivCollectForm } from "@/components/ArxivCollectForm";

const MAX_FILE_MB = 100;
type AcquisitionMode = "upload" | "arxiv";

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

function CollectionStatusCard({ dataset }: { dataset: Dataset }) {
  if (dataset.collection_status === "failed") {
    return (
      <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 p-4">
        <h3 className="text-sm font-semibold text-rose-800">Dataset preparation failed</h3>
        <p className="mt-1 text-xs text-rose-700">{dataset.collection_error || "An unknown error occurred."}</p>
      </div>
    );
  }
  return (
    <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-4">
      <div className="flex items-center gap-2">
        <span className="h-2 w-2 animate-pulse rounded-full bg-amber-500" />
        <h3 className="text-sm font-semibold text-amber-800">
          {dataset.collection_status === "queued" ? "Queued for collection…" : "Collecting from arXiv…"}
        </h3>
      </div>
      <p className="mt-1 text-xs text-amber-700">
        {dataset.arxiv_sample_size_per_year
          ? "This usually finishes in under 5 minutes."
          : "This usually finishes in under 8 minutes."}
      </p>
    </div>
  );
}

function DatasetContent() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [starting, setStarting] = useState<number | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [mode, setMode] = useState<AcquisitionMode>("upload");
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

  async function handleDelete(dataset: Dataset) {
    if (
      !window.confirm(
        `Delete "${dataset.filename}"? Any analyses run on this dataset will be deleted too. This cannot be undone.`
      )
    ) {
      return;
    }
    setDeletingId(dataset.id);
    try {
      await api.delete(`/api/datasets/${dataset.id}/`);
      setDatasets((prev) => prev.filter((d) => d.id !== dataset.id));
      show("Dataset deleted.", "success");
    } catch (err) {
      show(apiErrorMessage(err, "Could not delete dataset."), "error");
    } finally {
      setDeletingId(null);
    }
  }

  function updateDataset(updated: Dataset) {
    setDatasets((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
  }

  function upsertDataset(updated: Dataset) {
    setDatasets((prev) =>
      prev.some((d) => d.id === updated.id)
        ? prev.map((d) => (d.id === updated.id ? updated : d))
        : [updated, ...prev]
    );
  }

  return (
    <div className="flex min-h-screen flex-col">
      <TopNav />
      <div className="flex flex-1">
        <GlobalSidebar />
        <main className="flex-1 p-6">
          <h1 className="text-xl font-semibold text-slate-900">Datasets</h1>
          <p className="mt-1 text-sm text-slate-500">
            Bring in a research-paper dataset by uploading a file, or collect one directly from arXiv.
          </p>

          <div className="mt-6 inline-flex rounded-lg border border-slate-200 bg-white p-1">
            <button
              className={`rounded-md px-4 py-1.5 text-sm font-medium transition ${
                mode === "upload" ? "bg-brand-800 text-white" : "text-slate-600 hover:bg-slate-50"
              }`}
              onClick={() => setMode("upload")}
            >
              Upload Dataset
            </button>
            <button
              className={`rounded-md px-4 py-1.5 text-sm font-medium transition ${
                mode === "arxiv" ? "bg-brand-800 text-white" : "text-slate-600 hover:bg-slate-50"
              }`}
              onClick={() => setMode("arxiv")}
            >
              Fetch from arXiv
            </button>
          </div>

          {mode === "upload" ? (
            <div
              className="card mt-4 border-2 border-dashed border-slate-300 p-8 text-center"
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
          ) : (
            <ArxivCollectForm datasets={datasets} onDatasetUpdate={upsertDataset} />
          )}

          <h2 className="mt-8 text-sm font-semibold text-slate-700">Your Datasets</h2>
          <div className="mt-3 space-y-6">
            {loading ? (
              <p className="text-sm text-slate-400">Loading datasets...</p>
            ) : datasets.length === 0 ? (
              <p className="text-sm text-slate-400">No datasets uploaded yet.</p>
            ) : (
              datasets.map((d) => {
                const isCollecting = d.source === "arxiv" && d.collection_status !== "completed";
                return (
                  <div key={d.id} className="card p-5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <h2 className="font-medium text-slate-900">
                          {d.filename}{" "}
                          {d.is_demo && <span className="badge bg-brand-100 text-brand-700 ml-2">demo</span>}
                          {d.source === "arxiv" && (
                            <span className="badge bg-slate-100 text-slate-600 ml-2">arXiv</span>
                          )}
                        </h2>
                        <p className="text-xs text-slate-400">
                          {isCollecting
                            ? `Requested ${new Date(d.upload_date).toLocaleString()}`
                            : `${(d.file_size / 1024 / 1024).toFixed(2)} MB · ${
                                d.source === "arxiv" ? "Collected" : "Uploaded"
                              } ${new Date(d.upload_date).toLocaleString()}`}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        {!isCollecting && d.file_url && (
                          <a href={d.file_url} className="btn-secondary" download>
                            Download
                          </a>
                        )}
                        {d.validation_status === "valid" && !isCollecting && (
                          <button
                            className="btn-primary"
                            onClick={() => startAnalysis(d.id)}
                            disabled={starting === d.id}
                          >
                            {starting === d.id ? "Starting..." : "Start Research Analysis"}
                          </button>
                        )}
                        <button
                          className="text-rose-600 hover:underline disabled:opacity-50"
                          onClick={() => handleDelete(d)}
                          disabled={deletingId === d.id}
                        >
                          {deletingId === d.id ? "Deleting..." : "Delete"}
                        </button>
                      </div>
                    </div>

                    {isCollecting ? (
                      <CollectionStatusCard dataset={d} />
                    ) : d.validation_status === "needs_mapping" ? (
                      <ColumnMappingForm dataset={d} onMapped={updateDataset} />
                    ) : (
                      <>
                        {d.source === "arxiv" && d.collection_progress?.capped && (
                          <p className="mt-3 text-xs text-slate-400">
                            Collection was capped by the platform&apos;s 2-minute time budget — this dataset may not
                            include every matching paper.
                          </p>
                        )}
                        <ValidationReport dataset={d} />
                      </>
                    )}
                  </div>
                );
              })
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
