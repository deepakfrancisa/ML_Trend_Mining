"""
Assembles the full structured results payload (topics, keywords, trends,
relationships, research gaps, suggestions, summary) from a fitted BERTopic
model + trend report, ready to be POSTed to Django's internal callback.

All numbers here are computed from the actual uploaded dataset — nothing is
hard-coded (Full Stack Development Prompt sections 15-23, 43).
"""

import math

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

from .xai_explain import explain_with_shap, train_explainer_classifier

TOP_KEYWORDS_PER_TOPIC = 10
REPRESENTATIVE_DOCS_PER_TOPIC = 5
COVERAGE_TAIL_FRACTION = 0.2
SIMILARITY_THRESHOLD_FOR_GAP = 0.35
MAX_RELATIONSHIPS = 150
MAX_RESEARCH_GAPS = 8
MAX_SUGGESTIONS = 10
EXPLAINABILITY_TOP_N_TOPICS = 5


def _topic_vectors(df: pd.DataFrame, embeddings: np.ndarray, valid_topic_ids):
    """embeddings may be a dense SBERT array or (for very large datasets,
    see topic_modeling.LARGE_DATASET_THRESHOLD) a sparse TF-IDF matrix used
    as a stand-in -- .mean(axis=0) on a sparse matrix returns a np.matrix,
    so ravel() through np.asarray to normalize both cases to a 1D vector."""
    vectors = {}
    for tid in valid_topic_ids:
        mask = (df["Topic"] == tid).to_numpy()
        if mask.sum() == 0:
            continue
        vectors[tid] = np.asarray(embeddings[mask].mean(axis=0)).ravel()
    return vectors


def _classify_trend(growth: float, n_years: int) -> str:
    if n_years < 2:
        return "unknown"
    if growth > 0:
        return "emerging"
    if growth < 0:
        return "declining"
    return "stable"


def _readable_topic_name(raw_name: str, keywords: list) -> str:
    """BERTopic's default Name is like '3_model_language_task_data' — turn it
    into a readable title (Section 12: 'do not simply display numerical topic IDs')."""
    parts = raw_name.split("_")[1:] if raw_name else []
    if not parts and keywords:
        parts = [k["keyword"] for k in keywords[:4]]
    words = [p.replace("-", " ").title() for p in parts if p]
    return " / ".join(words) if words else raw_name


def _classify_coverage(rank: int, total: int) -> str:
    tail = max(1, math.ceil(total * COVERAGE_TAIL_FRACTION))
    if rank < tail:
        return "most_covered"
    if rank >= total - tail:
        return "less_covered"
    return "moderate"


def build_topics(df: pd.DataFrame, topic_model, trend_rep: dict, embeddings: np.ndarray):
    topic_info = topic_model.get_topic_info()
    valid_info = topic_info[topic_info["Topic"] != -1].sort_values("Count", ascending=False).reset_index(drop=True)

    total_valid_docs = int((df["Topic"] != -1).sum())
    yearwise = trend_rep["yearwise_counts"]
    growth_table = trend_rep["growth_table"]
    n_years = len([c for c in yearwise.columns])

    total_topics = len(valid_info)
    topics_out = []

    for rank, row in valid_info.iterrows():
        tid = int(row["Topic"])
        name = row["Name"]
        count = int(row["Count"])
        pct = round((count / total_valid_docs) * 100, 2) if total_valid_docs else 0.0

        keywords = [
            {"keyword": word, "weight": float(weight)}
            for word, weight in topic_model.get_topic(tid)[:TOP_KEYWORDS_PER_TOPIC]
            if weight and weight > 0
        ]

        topic_papers = df[df["Topic"] == tid]
        top_docs = topic_papers.sort_values("Topic_Confidence", ascending=False).head(REPRESENTATIVE_DOCS_PER_TOPIC)
        representative_docs = [
            {"title": str(r["Title"]), "year": int(r["Year"]) if pd.notna(r["Year"]) else None}
            for _, r in top_docs.iterrows()
        ]

        trend_points = []
        if name in yearwise.index:
            for year in yearwise.columns:
                trend_points.append({
                    "year": int(year),
                    "document_count": int(yearwise.loc[name, year]),
                })
            year_total = sum(p["document_count"] for p in trend_points) or 1
            for p in trend_points:
                p["percentage"] = round(p["document_count"] / year_total * 100, 2)

        growth = float(growth_table.loc[name, "Growth"]) if name in growth_table.index else 0.0
        years_present = topic_papers["Year"].dropna()
        first_year = int(years_present.min()) if len(years_present) else None
        last_year = int(years_present.max()) if len(years_present) else None

        topics_out.append({
            "topic_id": tid,
            "topic_name": _readable_topic_name(name, keywords),
            "document_count": count,
            "percentage": pct,
            "keywords": keywords,
            "representative_docs": representative_docs,
            "trend_points": trend_points,
            "growth": growth,
            "first_year": first_year,
            "last_year": last_year,
            "trend_classification": _classify_trend(growth, n_years),
            "coverage_classification": _classify_coverage(rank, total_topics),
        })

    return topics_out


def build_relationships(df: pd.DataFrame, embeddings: np.ndarray, topics_out: list):
    valid_ids = [t["topic_id"] for t in topics_out]
    id_to_name = {t["topic_id"]: t["topic_name"] for t in topics_out}
    vectors = _topic_vectors(df, embeddings, valid_ids)
    ids = [tid for tid in valid_ids if tid in vectors]
    if len(ids) < 2:
        return []

    matrix = np.array([vectors[tid] for tid in ids])
    sim_matrix = cosine_similarity(matrix)

    pairs = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            pairs.append({
                "topic_id_a": ids[i],
                "topic_id_b": ids[j],
                "topic_name_a": id_to_name[ids[i]],
                "topic_name_b": id_to_name[ids[j]],
                "similarity": round(float(sim_matrix[i, j]), 4),
            })
    pairs.sort(key=lambda p: p["similarity"], reverse=True)
    return pairs[:MAX_RELATIONSHIPS]


def build_research_gaps(topics_out: list, relationships: list):
    sim_lookup = {}
    for r in relationships:
        sim_lookup[(r["topic_id_a"], r["topic_id_b"])] = r["similarity"]
        sim_lookup[(r["topic_id_b"], r["topic_id_a"])] = r["similarity"]

    emerging = [t for t in topics_out if t["trend_classification"] == "emerging"]
    less_covered = [t for t in topics_out if t["coverage_classification"] == "less_covered"]
    candidates = []

    for a in less_covered:
        for b in emerging:
            if a["topic_id"] == b["topic_id"]:
                continue
            sim = sim_lookup.get((a["topic_id"], b["topic_id"]), 0.0)
            if sim <= SIMILARITY_THRESHOLD_FOR_GAP:
                candidates.append((a, b, sim))

    candidates.sort(key=lambda c: (c[2], -c[1]["growth"]))

    gaps = []
    for a, b, sim in candidates[:MAX_RESEARCH_GAPS]:
        overlap_level = "Low" if sim < 0.2 else "Moderate"
        gaps.append({
            "topic_id_a": a["topic_id"],
            "topic_id_b": b["topic_id"],
            "overlap_level": overlap_level,
            "recent_trend": "Increasing",
            "potential_direction": (
                f"Investigating how {a['topic_name']} techniques could be applied to or "
                f"combined with {b['topic_name']} research — these areas show limited overlap "
                f"in this dataset, while {b['topic_name']} is growing rapidly."
            ),
            "evidence": {
                "topic_a_papers": a["document_count"],
                "topic_b_papers": b["document_count"],
                "topic_b_growth": b["growth"],
                "similarity": sim,
            },
        })
    return gaps


def build_suggestions(topics_out: list, research_gaps: list):
    suggestions = []

    emerging = sorted(
        [t for t in topics_out if t["trend_classification"] == "emerging"],
        key=lambda t: t["growth"], reverse=True,
    )
    less_covered = [t for t in topics_out if t["coverage_classification"] == "less_covered"]

    for t in emerging[:5]:
        kw = [k["keyword"] for k in t["keywords"][:5]]
        suggestions.append({
            "title": f"Advancing {t['topic_name']}",
            "description": (
                f"{t['topic_name']} grew by {t['growth']:.0f} papers between "
                f"{t['first_year']} and {t['last_year']} in this dataset, making it one of the "
                f"fastest-growing research areas observed."
            ),
            "evidence": {"document_count": t["document_count"], "growth": t["growth"], "percentage": t["percentage"]},
            "supporting_topics": [t["topic_name"]],
            "keywords": kw,
            "research_question": f"What open problems remain in {t['topic_name']} given its recent growth?",
        })

    for t in less_covered[:3]:
        kw = [k["keyword"] for k in t["keywords"][:5]]
        suggestions.append({
            "title": f"Exploring Under-Represented {t['topic_name']}",
            "description": (
                f"{t['topic_name']} accounts for only {t['percentage']:.1f}% of papers in this "
                f"dataset, suggesting room for further exploration."
            ),
            "evidence": {"document_count": t["document_count"], "percentage": t["percentage"]},
            "supporting_topics": [t["topic_name"]],
            "keywords": kw,
            "research_question": f"What under-explored questions remain within {t['topic_name']}?",
        })

    for g in research_gaps[:MAX_SUGGESTIONS - len(suggestions)]:
        name_a, name_b = None, None
        # names are resolved by caller via topic_id lookups already embedded in potential_direction
        suggestions.append({
            "title": "Combining Under-Explored and Emerging Research Areas",
            "description": g["potential_direction"],
            "evidence": g["evidence"],
            "supporting_topics": [],
            "keywords": [],
            "research_question": "How can these two research areas be productively combined?",
        })

    return suggestions[:MAX_SUGGESTIONS]


def build_explainability_insights(df: pd.DataFrame, topics_out: list):
    """Trains the SHAP/LIME-ready classifier once, then explains the single
    most representative document for the top N topics (bounded compute).
    Returns (insights, clf, vectorizer) so callers needing the classifier
    later (e.g. for on-demand per-document explanations) don't have to
    retrain it from scratch on the full corpus."""
    try:
        clf, vectorizer, train_df, accuracy = train_explainer_classifier(df)
    except Exception:
        return {}, None, None, None

    top_topics = sorted(topics_out, key=lambda t: t["document_count"], reverse=True)[:EXPLAINABILITY_TOP_N_TOPICS]
    insights = {}
    for t in top_topics:
        if not t["representative_docs"]:
            continue
        sample_title = t["representative_docs"][0]["title"]
        matches = df.index[df["Title"] == sample_title]
        if len(matches) == 0:
            continue
        row = df.loc[matches[0]]
        try:
            shap_words = explain_with_shap(clf, vectorizer, row["clean_text"], top_k=6)
        except Exception:
            shap_words = []
        insights[t["topic_name"]] = {
            "sample_paper": sample_title,
            "confidence": float(row.get("Topic_Confidence") or 0),
            "top_keywords": [{"keyword": w, "contribution": float(v)} for w, v in shap_words],
        }
    return insights, clf, vectorizer, accuracy


def build_summary_content(topics_out: list, relationships: list, research_gaps: list, suggestions: list, explainability: dict, classifier_accuracy: float | None = None):
    most_covered = [t["topic_name"] for t in topics_out if t["coverage_classification"] == "most_covered"][:5]
    less_covered = [t["topic_name"] for t in topics_out if t["coverage_classification"] == "less_covered"][:5]
    emerging = sorted(
        [t for t in topics_out if t["trend_classification"] == "emerging"],
        key=lambda t: t["growth"], reverse=True,
    )[:5]

    major_trends = "No clear multi-year trend could be computed (insufficient year range)."
    if emerging:
        top = emerging[0]
        major_trends = (
            f"{len([t for t in topics_out if t['trend_classification']=='emerging'])} emerging topic(s) identified. "
            f"'{top['topic_name']}' grew the fastest, from {top['first_year']} to {top['last_year']} "
            f"(+{top['growth']:.0f} papers)."
        )

    major_findings = {
        "most_covered_topics": most_covered,
        "less_covered_topics": less_covered,
        "emerging_topics": [t["topic_name"] for t in emerging],
        "major_trends": major_trends,
        "topic_classifier_accuracy": round(float(classifier_accuracy), 4) if classifier_accuracy is not None else None,
    }

    top5_by_count = sorted(topics_out, key=lambda t: t["document_count"], reverse=True)[:5]
    rel_summary = "No strong topic relationships were detected."
    if relationships:
        top_rel = relationships[0]
        rel_summary = (
            f"{len(relationships)} topic relationship(s) computed; the strongest is between "
            f"'{top_rel['topic_name_a']}' and '{top_rel['topic_name_b']}' (similarity {top_rel['similarity']:.2f})."
        )
    topic_insights = {
        "important_research_areas": [t["topic_name"] for t in top5_by_count],
        "topic_relationships_summary": rel_summary,
    }

    research_opportunities = [g["potential_direction"] for g in research_gaps[:5]]
    recommended_directions = [s["title"] for s in suggestions[:5]]

    return {
        "major_findings": major_findings,
        "topic_insights": topic_insights,
        "explainability_insights": explainability,
        "research_opportunities": research_opportunities,
        "recommended_directions": recommended_directions,
    }
