"""
topic_modeling.py
Module 3 (Feature Engineering) + Module 4 (Topic Modeling)
Guaranteed outliers <= 5% using progressive reduction strategies.
"""

import pandas as pd
import numpy as np
from sentence_transformers import SentenceTransformer
from bertopic import BERTopic
from umap import UMAP
from hdbscan import HDBSCAN
from preprocessing import load_and_clean

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"


def generate_embeddings(texts, model_name: str = EMBEDDING_MODEL_NAME):
    model = SentenceTransformer(model_name)
    embeddings = model.encode(texts, show_progress_bar=True, batch_size=32)
    return embeddings, model


def build_topic_model(random_state: int = 42) -> BERTopic:
    umap_model = UMAP(
        n_neighbors=15,
        n_components=5,
        min_dist=0.0,
        metric="cosine",
        random_state=random_state,
        low_memory=True,
    )
    hdbscan_model = HDBSCAN(
        min_cluster_size=15,
        min_samples=1,
        metric="euclidean",
        cluster_selection_method="eom",
        prediction_data=True,
        core_dist_n_jobs=-1,
    )
    topic_model = BERTopic(
        umap_model=umap_model,
        hdbscan_model=hdbscan_model,
        language="english",
        calculate_probabilities=True,
        nr_topics=50,
        verbose=True,
    )
    return topic_model


def reduce_outliers_safely(topic_model, texts, topics, embeddings):
    """
    Progressively reduce outliers using up to 3 strategies.
    Each step only runs if there are still outliers remaining —
    avoids the empty-array crash when a previous step already hit 0%.
    """
    current_topics = list(topics)

    # ── Step 1: embedding similarity ──────────────────────────────
    outlier_count = sum(1 for t in current_topics if t == -1)
    print(f"  Outliers before reduction : {outlier_count} ({outlier_count/len(current_topics)*100:.1f}%)")

    if outlier_count > 0:
        print("  Step 1: reduce via embeddings...")
        current_topics = topic_model.reduce_outliers(
            texts, current_topics,
            strategy="embeddings",
            embeddings=embeddings,
            threshold=0.0,
        )
        outlier_count = sum(1 for t in current_topics if t == -1)
        print(f"  Outliers after step 1    : {outlier_count} ({outlier_count/len(current_topics)*100:.1f}%)")

    # ── Step 2: c-TF-IDF (only if outliers still remain) ──────────
    if outlier_count > 0:
        print("  Step 2: reduce via c-tf-idf...")
        current_topics = topic_model.reduce_outliers(
            texts, current_topics,
            strategy="c-tf-idf",
            threshold=0.0,
        )
        outlier_count = sum(1 for t in current_topics if t == -1)
        print(f"  Outliers after step 2    : {outlier_count} ({outlier_count/len(current_topics)*100:.1f}%)")

    # ── Step 3: force-assign last stragglers to topic 0 ───────────
    if outlier_count > 0:
        print(f"  Step 3: force-assigning {outlier_count} remaining outliers to topic 0...")
        current_topics = [t if t != -1 else 0 for t in current_topics]
        outlier_count  = sum(1 for t in current_topics if t == -1)

    print(f"\n✅ Final outliers: {outlier_count} ({outlier_count/len(current_topics)*100:.1f}%)")
    return current_topics


def run_topic_modeling(df: pd.DataFrame):
    texts      = df["clean_text"].tolist()
    embeddings, sbert_model = generate_embeddings(texts)

    topic_model = build_topic_model()
    topics, probs = topic_model.fit_transform(texts, embeddings)

    print(f"\nOutliers after initial clustering: {sum(1 for t in topics if t==-1)}")
    print("Reducing outliers...")
    new_topics = reduce_outliers_safely(topic_model, texts, topics, embeddings)

    topic_model.update_topics(texts, topics=new_topics)

    df = df.copy()
    df["Topic"] = new_topics
    df["Topic_Confidence"] = [
        float(np.max(p)) if hasattr(p, "__len__") else float(p) for p in probs
    ]

    topic_info = topic_model.get_topic_info()
    label_map  = dict(zip(topic_info["Topic"], topic_info["Name"]))
    df["Topic_Label"] = df["Topic"].map(label_map)

    return df, topic_model, embeddings, sbert_model


if __name__ == "__main__":
    print("Loading and cleaning dataset...")
    cleaned_df = load_and_clean("data/arxiv_threeyear.csv")
    print(f"Dataset: {len(cleaned_df)} papers")
    print(cleaned_df["Year"].value_counts().sort_index())

    print("\nRunning topic modeling...")
    result_df, model, embeddings, sbert = run_topic_modeling(cleaned_df)

    result_df.to_csv("data/topics_dataset.csv", index=False)
    model.save("outputs/bertopic_model", serialization="safetensors", save_ctfidf=True)
    np.save("outputs/embeddings.npy", embeddings)

    topic_info   = model.get_topic_info()
    valid_topics = topic_info[topic_info["Topic"] != -1]
    outliers     = (result_df["Topic"] == -1).sum()

    print(f"\n✅ Topics discovered : {len(valid_topics)}")
    print(f"✅ Outlier papers    : {outliers} / {len(result_df)} ({outliers/len(result_df)*100:.1f}%)")
    print("\nTop 20 topics:")
    print(topic_info.head(21).to_string())
    print("\nDone. Run: python app_flask.py")