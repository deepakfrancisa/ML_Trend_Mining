import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .arxiv_jobs import start_arxiv_collection_async
from .jobs import start_pipeline_async
from .pipeline.xai_explain import explain_paper
from .schemas import ArxivCollectRequest, ExplainRequest, ProcessRequest
from .state import EXPLAIN_CACHE, JOB_STORE

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Research Mining ML Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:8000", "http://localhost:8000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/process", status_code=202)
def process(req: ProcessRequest):
    JOB_STORE[req.analysis_id] = {"status": "processing", "stage": "preprocessing", "error": None}
    start_pipeline_async(
        analysis_id=req.analysis_id,
        dataset_path=req.dataset_path,
        title_column=req.title_column,
        abstract_column=req.abstract_column,
        year_column=req.year_column,
        callback_url=req.callback_url,
        callback_token=req.callback_token,
        nr_topics=req.nr_topics,
    )
    return {"message": "Processing started", "analysis_id": req.analysis_id}


@app.get("/status/{analysis_id}")
def status(analysis_id: int):
    job = JOB_STORE.get(analysis_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Unknown analysis_id")
    return job


@app.post("/arxiv/collect", status_code=202)
def arxiv_collect(req: ArxivCollectRequest):
    start_arxiv_collection_async(
        dataset_id=req.dataset_id,
        category=req.category,
        start_year=req.start_year,
        end_year=req.end_year,
        sample_size_per_year=req.sample_size_per_year,
        callback_url=req.callback_url,
        callback_token=req.callback_token,
    )
    return {"message": "Collection started", "dataset_id": req.dataset_id}


@app.post("/explain")
def explain(req: ExplainRequest):
    cached = EXPLAIN_CACHE.get(req.analysis_id)
    if not cached or cached.get("clf") is None:
        raise HTTPException(
            status_code=404,
            detail="No cached explainer for this analysis (service may have restarted since it completed).",
        )
    df = cached["df"]
    matches = df.index[df["Title"] == req.title]
    if len(matches) == 0:
        raise HTTPException(status_code=404, detail="Paper not found in this analysis.")

    result = explain_paper(df, int(matches[0]), cached["clf"], cached["vectorizer"])
    confidence = result["confidence"]
    return {
        "title": result["title"],
        "assigned_topic": result["assigned_topic"],
        "confidence": float(confidence) if confidence is not None else None,
        "shap_keywords": [{"keyword": w, "contribution": v} for w, v in result["shap_keywords"]],
        "lime_keywords": [{"keyword": w, "weight": v} for w, v in result["lime_keywords"]],
    }
