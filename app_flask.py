"""
app_flask.py
Module 7: Visualization Dashboard (Flask version)
Run with:
    python app_flask.py
Then open:
    http://127.0.0.1:5000
"""

import os
import io
import base64
import json

import pandas as pd
import numpy as np
import plotly.express as px

_PLOTLYJS_DTYPE_MAP = {
    "i1": "int8",  "u1": "uint8",  "i2": "int16", "u2": "uint16",
    "i4": "int32", "u4": "uint32", "f4": "float32","f8": "float64",
}

def _decode_bdata(obj):
    if isinstance(obj, dict):
        if "dtype" in obj and "bdata" in obj and obj["dtype"] in _PLOTLYJS_DTYPE_MAP:
            raw = base64.b64decode(obj["bdata"])
            arr = np.frombuffer(raw, dtype=_PLOTLYJS_DTYPE_MAP[obj["dtype"]])
            if "shape" in obj:
                shape = tuple(int(x) for x in obj["shape"].split(","))
                arr = arr.reshape(shape)
            return arr.tolist()
        return {k: _decode_bdata(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_decode_bdata(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return _decode_bdata(obj.tolist())
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    return obj

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from wordcloud import WordCloud
from flask import Flask, render_template, request, jsonify

from preprocessing import load_and_clean
from topic_modeling import run_topic_modeling
from trend_analysis import trend_report
from xai_explain import train_explainer_classifier, explain_paper

app = Flask(__name__)

# ---- FIXED: point to the merged multi-year dataset ----
DATA_PATH    = "data/arxiv_multiyear.csv"
TOPICS_CACHE = "data/topics_dataset.csv"

_cache = {}

def get_clean_data():
    if "clean_df" not in _cache:
        _cache["clean_df"] = load_and_clean(DATA_PATH)
    return _cache["clean_df"]

def get_topic_results():
    if "topics_df" not in _cache:
        if os.path.exists(TOPICS_CACHE):
            topics_df = pd.read_csv(TOPICS_CACHE)
            bertopic_model = None
        else:
            df = get_clean_data()
            topics_df, bertopic_model, embeddings, sbert = run_topic_modeling(df)
            topics_df.to_csv(TOPICS_CACHE, index=False)
        _cache["topics_df"] = topics_df
        _cache["bertopic_model"] = bertopic_model
    return _cache["topics_df"], _cache["bertopic_model"]

def get_explainer():
    if "clf" not in _cache:
        topics_df, _ = get_topic_results()
        clf, vectorizer, train_df = train_explainer_classifier(topics_df)
        _cache["clf"], _cache["vectorizer"], _cache["train_df"] = clf, vectorizer, train_df
    return _cache["clf"], _cache["vectorizer"], _cache["train_df"]

def get_valid_topics(topics_df):
    return sorted(topics_df.loc[topics_df["Topic"] != -1, "Topic_Label"].unique())

def fig_to_json(fig):
    plain = _decode_bdata(fig.to_dict())
    return json.dumps(plain)

BLUEPRINT_COLORWAY = ["#00e5ff","#ffb000","#39ff8c","#ff5c5c","#7dd3fc","#fcd34d"]
INK        = "#06090c"
INK_SOFT   = "#5f7883"
GRID_LINE  = "rgba(0,229,255,0.12)"
AXIS_LINE  = "rgba(0,229,255,0.28)"

def style_fig_dark(fig):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=INK_SOFT, family="JetBrains Mono, Consolas, monospace", size=12),
        colorway=BLUEPRINT_COLORWAY,
        margin=dict(t=30, r=20, l=55, b=40),
        legend=dict(font=dict(color=INK_SOFT)),
        xaxis=dict(gridcolor=GRID_LINE, zerolinecolor=GRID_LINE, linecolor=AXIS_LINE),
        yaxis=dict(gridcolor=GRID_LINE, zerolinecolor=GRID_LINE, linecolor=AXIS_LINE),
    )
    return fig

# ============================== HOME ========================================
@app.route("/")
def home():
    topics_df, _ = get_topic_results()
    valid_topics  = get_valid_topics(topics_df)

    metrics = {
        "total_papers": len(topics_df),
        "total_topics": len(valid_topics),
        "year_range":   f"{topics_df['Year'].min()}\u2013{topics_df['Year'].max()}",
        "outliers":     int((topics_df["Topic"] == -1).sum()),
    }

    year_counts = topics_df["Year"].value_counts().sort_index()
    fig = px.bar(x=year_counts.index, y=year_counts.values,
                 labels={"x": "Year", "y": "Number of Papers"})
    style_fig_dark(fig)
    fig.update_traces(marker_color="#00e5ff")

    sample = topics_df[["Title","Year","Topic_Label"]].head(10).to_dict(orient="records")
    return render_template("home.html", active="home",
                           metrics=metrics, chart_json=fig_to_json(fig), sample=sample)

# ============================ TOPIC EXPLORER ================================
@app.route("/topic-explorer")
def topic_explorer():
    topics_df, bertopic_model = get_topic_results()
    valid_topics  = get_valid_topics(topics_df)

    selected_topic = request.args.get("topic") or (valid_topics[0] if valid_topics else None)
    topic_papers   = topics_df[topics_df["Topic_Label"] == selected_topic]

    keywords = []
    if bertopic_model is not None and len(topic_papers):
        topic_id = topic_papers["Topic"].iloc[0]
        keywords = [w for w, _ in bertopic_model.get_topic(topic_id)]

    yearly = topic_papers.groupby("Year").size()
    fig = px.line(x=yearly.index, y=yearly.values, markers=True,
                  labels={"x": "Year", "y": "Papers"})
    style_fig_dark(fig)
    fig.update_traces(line=dict(color="#ffb000", width=2.5),
                      marker=dict(size=7, color="#00e5ff"))

    papers = topic_papers[["Title","Authors","Year"]].head(15).to_dict(orient="records")
    return render_template("topic_explorer.html", active="topic",
                           topics=valid_topics, selected_topic=selected_topic,
                           num_papers=len(topic_papers),
                           avg_conf=(f"{topic_papers['Topic_Confidence'].mean():.2f}"
                                     if len(topic_papers) else "N/A"),
                           keywords=keywords, chart_json=fig_to_json(fig),
                           papers=papers, model_missing=(bertopic_model is None))

# =========================== TREND DASHBOARD ================================
@app.route("/trend-dashboard")
def trend_dashboard():
    topics_df, _ = get_topic_results()
    report = trend_report(topics_df, top_n=10)

    pivot = report["yearwise_counts"]
    heatmap_fig = px.imshow(pivot, aspect="auto",
                             labels=dict(x="Year", y="Topic", color="Papers"),
                             color_continuous_scale=[[0, "#06090c"], [0.45, "#0a4a56"], [0.75, "#00b8d4"], [1, "#00e5ff"]])
    style_fig_dark(heatmap_fig)
    heatmap_fig.update_layout(
        coloraxis_colorbar=dict(tickfont=dict(color=INK_SOFT)),
        margin=dict(t=30, r=20, l=200, b=40),
    )

    emerging = (report["emerging_topics"][["Growth","Total_Papers"]]
                .reset_index().to_dict(orient="records"))
    declining = (report["declining_topics"][["Growth","Total_Papers"]]
                 .reset_index().to_dict(orient="records"))

    from matplotlib.colors import LinearSegmentedColormap
    blueprint_cmap = LinearSegmentedColormap.from_list(
        "blueprint", ["#ffb000", "#39ff8c", "#00e5ff", "#7dd3fc"]
    )

    text_blob = " ".join(topics_df["clean_text"].tolist())
    wc = WordCloud(width=1000, height=400, background_color="#06090c",
                   colormap=blueprint_cmap, prefer_horizontal=0.9).generate(text_blob)
    fig_wc, ax = plt.subplots(figsize=(12, 5))
    fig_wc.patch.set_facecolor("#06090c")
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    buf = io.BytesIO()
    fig_wc.savefig(buf, format="png", bbox_inches="tight", facecolor="#06090c")
    plt.close(fig_wc)
    wc_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")

    return render_template("trend_dashboard.html", active="trend",
                           heatmap_json=fig_to_json(heatmap_fig),
                           emerging=emerging, declining=declining, wc_b64=wc_b64)

# ========================= EXPLAINABLE AI ===================================
@app.route("/xai-dashboard")
def xai_dashboard():
    topics_df, _ = get_topic_results()
    titles = topics_df["Title"].tolist()
    return render_template("xai_dashboard.html", active="xai", titles=titles)

@app.route("/api/explain")
def api_explain():
    title = request.args.get("title", "")
    topics_df, _ = get_topic_results()
    clf, vectorizer, _ = get_explainer()

    matches = topics_df.index[topics_df["Title"] == title]
    if len(matches) == 0:
        return jsonify({"error": "Paper not found"}), 404
    row_index = int(matches[0])

    result = explain_paper(topics_df, row_index, clf, vectorizer)

    shap_df = pd.DataFrame(result["shap_keywords"], columns=["Keyword","SHAP Value"])
    lime_df = pd.DataFrame(result["lime_keywords"], columns=["Keyword","LIME Weight"])

    shap_fig = px.bar(shap_df, x="SHAP Value", y="Keyword", orientation="h",
                       color_discrete_sequence=["#00e5ff"])
    lime_fig = px.bar(lime_df, x="LIME Weight", y="Keyword", orientation="h",
                       color_discrete_sequence=["#ffb000"])
    style_fig_dark(shap_fig)
    style_fig_dark(lime_fig)
    shap_fig.update_layout(margin=dict(t=20, r=20, l=100, b=40), showlegend=False)
    lime_fig.update_layout(margin=dict(t=20, r=20, l=100, b=40), showlegend=False)

    confidence = result["confidence"]
    return jsonify({
        "assigned_topic": result["assigned_topic"],
        "confidence": (float(confidence)
                       if confidence is not None and not pd.isna(confidence) else None),
        "shap_chart": _decode_bdata(shap_fig.to_dict()),
        "lime_chart": _decode_bdata(lime_fig.to_dict()),
    })

# ========================= RESEARCH GAP =====================================
@app.route("/research-gap")
def research_gap():
    topics_df, _ = get_topic_results()
    report = trend_report(topics_df, top_n=15)
    pivot  = report["growth_table"]

    fast_growing  = (pivot.sort_values("Growth", ascending=False)
                     [["Growth","Total_Papers"]].head(10)
                     .reset_index().to_dict(orient="records"))
    less_explored = (pivot.sort_values("Total_Papers", ascending=True)
                     [["Total_Papers","Growth"]].head(10)
                     .reset_index().to_dict(orient="records"))

    return render_template("research_gap.html", active="gap",
                           fast_growing=fast_growing, less_explored=less_explored)

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000,use_reloader=False)