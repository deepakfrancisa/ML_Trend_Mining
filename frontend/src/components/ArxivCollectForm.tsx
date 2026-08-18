"use client";

import { useEffect, useRef, useState } from "react";
import api, { apiErrorMessage } from "@/lib/api";
import { useToast } from "@/components/Toast";
import { Dataset } from "@/lib/types";

const CATEGORIES: { value: string; label: string }[] = [{ value: "cs.LG", label: "Machine Learning (cs.LG)" }];
const CURRENT_YEAR = new Date().getFullYear();
const MIN_YEAR = 1991;
const YEARS = Array.from({ length: CURRENT_YEAR - MIN_YEAR + 1 }, (_, i) => CURRENT_YEAR - i);
const IN_PROGRESS_STATUSES: Dataset["collection_status"][] = ["queued", "collecting"];

function CalendarIcon() {
  return (
    <svg
      viewBox="0 0 20 20"
      fill="none"
      className="h-4 w-4 text-slate-400"
      aria-hidden="true"
    >
      <rect x="3" y="4" width="14" height="13" rx="2" stroke="currentColor" strokeWidth="1.5" />
      <path d="M3 8h14M7 2.5v3M13 2.5v3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function YearPicker({
  id,
  label,
  value,
  onChange,
  error,
}: {
  id: string;
  label: string;
  value: number | "";
  onChange: (value: number | "") => void;
  error?: string;
}) {
  return (
    <div>
      <label htmlFor={id} className="label">
        {label} <span className="text-rose-500">*</span>
      </label>
      <div className="relative">
        <span className="pointer-events-none absolute inset-y-0 left-3 flex items-center">
          <CalendarIcon />
        </span>
        <select
          id={id}
          className={`input pl-9 ${error ? "border-rose-400 focus:border-rose-500 focus:ring-rose-500" : ""}`}
          value={value}
          onChange={(e) => onChange(e.target.value ? Number(e.target.value) : "")}
        >
          <option value="">Select year</option>
          {YEARS.map((y) => (
            <option key={y} value={y}>
              {y}
            </option>
          ))}
        </select>
      </div>
      {error && <p className="mt-1 text-xs text-rose-600">{error}</p>}
    </div>
  );
}

function progressLabel(dataset: Dataset): string {
  if (dataset.collection_status === "queued") return "Queued…";
  if (dataset.collection_status === "collecting") {
    const budget = dataset.arxiv_sample_size_per_year ? "5" : "8";
    return `Collecting from arXiv (usually under ${budget} minutes)…`;
  }
  return "";
}

export function ArxivCollectForm({
  datasets,
  onDatasetUpdate,
}: {
  datasets: Dataset[];
  onDatasetUpdate: (dataset: Dataset) => void;
}) {
  const [category, setCategory] = useState(CATEGORIES[0].value);
  const [startYear, setStartYear] = useState<number | "">("");
  const [endYear, setEndYear] = useState<number | "">("");
  const [sampleSize, setSampleSize] = useState("");
  const [filename, setFilename] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);
  const [activeDataset, setActiveDataset] = useState<Dataset | null>(null);
  const pollTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const { show } = useToast();

  // Resume tracking an in-progress collection after a page refresh.
  useEffect(() => {
    if (activeDataset) return;
    const inProgress = datasets.find(
      (d) => d.source === "arxiv" && IN_PROGRESS_STATUSES.includes(d.collection_status)
    );
    if (inProgress) {
      setActiveDataset(inProgress);
      pollStatus(inProgress.id);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [datasets]);

  useEffect(() => {
    return () => {
      if (pollTimer.current) clearTimeout(pollTimer.current);
    };
  }, []);

  function pollStatus(id: number) {
    async function poll() {
      try {
        const resp = await api.get<Dataset>(`/api/datasets/${id}/`);
        setActiveDataset(resp.data);
        onDatasetUpdate(resp.data);
        if (IN_PROGRESS_STATUSES.includes(resp.data.collection_status)) {
          pollTimer.current = setTimeout(poll, 3000);
        } else if (resp.data.collection_status === "completed") {
          show("Dataset prepared successfully.", "success");
        } else if (resp.data.collection_status === "failed") {
          show(resp.data.collection_error || "Dataset preparation failed.", "error");
        }
      } catch {
        pollTimer.current = setTimeout(poll, 5000);
      }
    }
    poll();
  }

  function validate(): boolean {
    const errs: Record<string, string> = {};
    if (!category) errs.category = "Please select a category.";
    if (!startYear) errs.startYear = "Starting year is required.";
    if (!endYear) errs.endYear = "Ending year is required.";
    if (startYear && endYear && Number(endYear) < Number(startYear)) {
      errs.endYear = "Ending year must not be earlier than the starting year.";
    }
    const sample = sampleSize.trim();
    if (sample && !/^[1-9]\d*$/.test(sample)) {
      errs.sampleSize = "Enter a positive whole number, or leave blank to collect all papers for each year.";
    }
    const name = filename.trim();
    if (!name) {
      errs.filename = "Filename is required.";
    } else if (/[<>:"/\\|?*]/.test(name)) {
      errs.filename = "Filename contains invalid characters.";
    } else if (!/\.(csv|json)$/i.test(name)) {
      errs.filename = "Filename must end with .csv or .json.";
    }
    setErrors(errs);
    return Object.keys(errs).length === 0;
  }

  const isBusy = submitting || (!!activeDataset && IN_PROGRESS_STATUSES.includes(activeDataset.collection_status));

  async function submit() {
    if (isBusy) return; // prevent duplicate download requests
    if (!validate()) return;

    setSubmitting(true);
    try {
      const resp = await api.post<Dataset>("/api/datasets/arxiv/collect/", {
        category,
        start_year: Number(startYear),
        end_year: Number(endYear),
        sample_size_per_year: sampleSize.trim() ? Number(sampleSize.trim()) : null,
        filename: filename.trim(),
      });
      setActiveDataset(resp.data);
      onDatasetUpdate(resp.data);
      show("Started preparing your dataset from arXiv.", "success");
      pollStatus(resp.data.id);
    } catch (err) {
      show(apiErrorMessage(err, "Could not start dataset collection."), "error");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="card mt-6 p-6">
      <h2 className="text-sm font-semibold text-slate-700">Collect from arXiv</h2>
      <p className="mt-1 text-xs text-slate-500">
        Fetch research papers directly from arXiv by category and publication year range.
      </p>

      <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="arxiv-category" className="label">
            arXiv Category <span className="text-rose-500">*</span>
          </label>
          <select
            id="arxiv-category"
            className={`input ${errors.category ? "border-rose-400" : ""}`}
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            {CATEGORIES.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>
          {errors.category && <p className="mt-1 text-xs text-rose-600">{errors.category}</p>}
        </div>

        <div>
          <label htmlFor="arxiv-sample-size" className="label">
            Sample Size for Each Year <span className="text-slate-400">(optional)</span>
          </label>
          <input
            id="arxiv-sample-size"
            type="text"
            inputMode="numeric"
            placeholder="e.g. 500 per year — leave blank for all papers"
            className={`input ${errors.sampleSize ? "border-rose-400" : ""}`}
            value={sampleSize}
            onChange={(e) => setSampleSize(e.target.value)}
          />
          {errors.sampleSize && <p className="mt-1 text-xs text-rose-600">{errors.sampleSize}</p>}
        </div>

        <YearPicker
          id="arxiv-start-year"
          label="Starting Year"
          value={startYear}
          onChange={setStartYear}
          error={errors.startYear}
        />
        <YearPicker
          id="arxiv-end-year"
          label="Ending Year"
          value={endYear}
          onChange={setEndYear}
          error={errors.endYear}
        />

        <div className="sm:col-span-2">
          <label htmlFor="arxiv-filename" className="label">
            File Name <span className="text-rose-500">*</span>
          </label>
          <input
            id="arxiv-filename"
            type="text"
            placeholder="machine_learning_papers.csv"
            className={`input ${errors.filename ? "border-rose-400" : ""}`}
            value={filename}
            onChange={(e) => setFilename(e.target.value)}
          />
          {errors.filename && <p className="mt-1 text-xs text-rose-600">{errors.filename}</p>}
        </div>
      </div>

      <button className="btn-primary mt-5" onClick={submit} disabled={isBusy}>
        {isBusy && activeDataset ? progressLabel(activeDataset) || "Preparing dataset…" : "Download Dataset"}
      </button>

      {activeDataset?.collection_status === "failed" && (
        <p className="mt-3 text-sm text-rose-600">
          {activeDataset.collection_error || "Dataset preparation failed."}
        </p>
      )}
    </div>
  );
}
