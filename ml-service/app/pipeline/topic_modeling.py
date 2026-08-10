"""
Module 4/5: Feature Engineering (Sentence-BERT) + Topic Modeling (BERTopic).
Ported from the original prototype's topic_modeling.py — guarantees outliers
<= a small percentage via progressive reduction strategies.
"""

import numpy as np
import pandas as pd
from bertopic import BERTopic
from hdbscan import HDBSCAN
from sentence_transformers import SentenceTransformer
from umap import UMAP

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"


def generate_embeddings(texts, model_name: str = EMBEDDING_MODEL_NAME):
    model = SentenceTransformer(model_name)
    embeddings = model.encode(texts, show_progress_bar=True, batch_size=64)
    return embeddings, model


def build_topic_model(random_state: int = 42, nr_topics=50) -> BERTopic:
    umap_model = UMAP(
        n_neighbors=15,
        n_components=5,
        min_dist=0.0,
        metric="cosine",
        random_state=random_state,
        # low_memory trades speed for a smaller memory footprint; for typical
        # upload sizes on a dev machine the speed is worth the extra RAM.
        low_memory=False,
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
        nr_topics=nr_topics,
        verbose=True,
    )
    return topic_model


def reduce_outliers_safely(topic_model, texts, topics, embeddings):
    current_topics = list(topics)

    outlier_count = sum(1 for t in current_topics if t == -1)

    if outlier_count > 0:
        current_topics = topic_model.reduce_outliers(
            texts, current_topics, strategy="embeddings", embeddings=embeddings, threshold=0.0
        )
        outlier_count = sum(1 for t in current_topics if t == -1)

    if outlier_count > 0:
        current_topics = topic_model.reduce_outliers(
            texts, current_topics, strategy="c-tf-idf", threshold=0.0
        )
        outlier_count = sum(1 for t in current_topics if t == -1)

    if outlier_count > 0:
        current_topics = [t if t != -1 else 0 for t in current_topics]

    return current_topics


def run_topic_modeling(df: pd.DataFrame, nr_topics=50):
    texts = df["clean_text"].tolist()
    embeddings, sbert_model = generate_embeddings(texts)

    topic_model = build_topic_model(nr_topics=nr_topics)
    topics, probs = topic_model.fit_transform(texts, embeddings)

    new_topics = reduce_outliers_safely(topic_model, texts, topics, embeddings)
    topic_model.update_topics(texts, topics=new_topics)

    df = df.copy()
    df["Topic"] = new_topics
    df["Topic_Confidence"] = [
        float(np.max(p)) if hasattr(p, "__len__") else float(p) for p in probs
    ]

    topic_info = topic_model.get_topic_info()
    label_map = dict(zip(topic_info["Topic"], topic_info["Name"]))
    df["Topic_Label"] = df["Topic"].map(label_map)

    return df, topic_model, embeddings, sbert_model
