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
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from umap import UMAP

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

# SBERT inference is the dominant cost of the whole pipeline on CPU-only
# hosts (measured ~30 docs/sec stock PyTorch on a 12-core machine, no GPU).
# Above this document count it's not feasible to embed every document within
# a tight time budget, so we embed + fit BERTopic on a bounded representative
# sample only, then label every remaining document with a TF-IDF classifier
# trained on that sample's assignments (thousands of docs/sec, no transformer
# inference at all) instead of embedding the full corpus. update_topics()
# still recomputes c-TF-IDF keyword representations from the FULL corpus, so
# topic keywords stay accurate at full scale even though the semantic
# clustering itself was fit on a subsample.
LARGE_DATASET_THRESHOLD = 8000
FIT_SAMPLE_SIZE = 4000

# Cuts token-processing cost roughly in half vs. the model's 256-token
# default. Topic modeling only needs enough signal to place a document in a
# cluster, not the full abstract verbatim.
MAX_SEQ_LENGTH = 128
ENCODE_BATCH_SIZE = 128

# Reused for both the large-dataset topic-assignment classifier and outlier
# reduction's c-tf-idf fallback.
CLASSIFIER_MAX_FEATURES = 5000


def _load_embedding_model(model_name: str = EMBEDDING_MODEL_NAME) -> SentenceTransformer:
    """INT8-quantized ONNX Runtime measured ~3x faster than stock PyTorch for
    this model on CPU. Falls back to the plain backend if the optional
    onnx/optimum extras aren't installed."""
    try:
        model = SentenceTransformer(
            model_name,
            backend="onnx",
            model_kwargs={"file_name": "onnx/model_quint8_avx2.onnx"},
        )
    except Exception:
        model = SentenceTransformer(model_name)
    model.max_seq_length = MAX_SEQ_LENGTH
    return model


def generate_embeddings(texts, model_name: str = EMBEDDING_MODEL_NAME):
    model = _load_embedding_model(model_name)
    embeddings = model.encode(texts, show_progress_bar=True, batch_size=ENCODE_BATCH_SIZE)
    return embeddings, model


def build_topic_model(random_state: int = 42, nr_topics="auto") -> BERTopic:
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
        # False still yields a per-document confidence score (HDBSCAN's cheap
        # assigned-cluster membership strength) -- True additionally computes
        # the full per-topic probability distribution for every document
        # (hdbscan.all_points_membership_vectors), which is dramatically more
        # expensive and not something this app actually uses.
        calculate_probabilities=False,
        # "auto" (rather than a fixed count like 50) lets the number of final
        # topics come from the data itself: HDBSCAN first finds however many
        # natural clusters the corpus actually contains, then "auto" only
        # merges topics that are near-duplicates of each other (BERTopic's
        # own similarity-based reduction) instead of force-collapsing down to
        # an arbitrary constant. A small, homogeneous dataset naturally ends
        # up with fewer topics; a large, diverse one ends up with more.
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


def _assign_topics_with_classifier(all_texts, sample_idx, sample_topics, n_docs):
    """Label every document with a topic using a TF-IDF + LogisticRegression
    classifier trained only on the sample's BERTopic assignments -- this is
    orders of magnitude faster than transformer inference and is how we keep
    total runtime roughly flat regardless of corpus size beyond the sample.

    Returns (topics, confidence, doc_vectors) where doc_vectors is the
    full-corpus TF-IDF matrix, reused downstream as a stand-in for embeddings
    (topic-relationship similarity) since we don't have SBERT vectors for
    documents outside the sample.
    """
    vectorizer = TfidfVectorizer(max_features=CLASSIFIER_MAX_FEATURES)
    doc_vectors = vectorizer.fit_transform(all_texts)

    sample_topics = np.asarray(sample_topics)
    clf = LogisticRegression(max_iter=300)
    clf.fit(doc_vectors[sample_idx], sample_topics)

    proba = clf.predict_proba(doc_vectors)
    topics = clf.classes_[np.argmax(proba, axis=1)]
    confidence = proba.max(axis=1)

    # The sample's own HDBSCAN-derived assignments are authoritative --
    # keep them as-is rather than the classifier's (possibly different)
    # guess on the data it was trained on.
    topics = topics.astype(object)
    topics[sample_idx] = sample_topics
    class_index = {c: i for i, c in enumerate(clf.classes_)}
    for pos, tid in zip(sample_idx, sample_topics):
        idx = class_index.get(tid)
        confidence[pos] = proba[pos, idx] if idx is not None else 1.0

    return topics.astype(int).tolist(), confidence, doc_vectors


def run_topic_modeling(df: pd.DataFrame, nr_topics="auto", random_state: int = 42):
    texts = df["clean_text"].tolist()
    n_docs = len(texts)
    rng = np.random.RandomState(random_state)

    if n_docs > LARGE_DATASET_THRESHOLD:
        sample_idx = rng.choice(n_docs, size=FIT_SAMPLE_SIZE, replace=False)
        sample_texts = [texts[i] for i in sample_idx]

        sample_embeddings, sbert_model = generate_embeddings(sample_texts)
        topic_model = build_topic_model(nr_topics=nr_topics, random_state=random_state)
        sample_topics, _ = topic_model.fit_transform(sample_texts, sample_embeddings)
        sample_topics = reduce_outliers_safely(topic_model, sample_texts, sample_topics, sample_embeddings)

        new_topics, confidence, embeddings = _assign_topics_with_classifier(
            texts, sample_idx, sample_topics, n_docs
        )
        topic_model.update_topics(texts, topics=new_topics)
    else:
        embeddings, sbert_model = generate_embeddings(texts)
        topic_model = build_topic_model(nr_topics=nr_topics, random_state=random_state)
        topics, probs = topic_model.fit_transform(texts, embeddings)
        new_topics = reduce_outliers_safely(topic_model, texts, topics, embeddings)
        topic_model.update_topics(texts, topics=new_topics)
        confidence = [float(np.max(p)) if hasattr(p, "__len__") else float(p) for p in probs]

    df = df.copy()
    df["Topic"] = new_topics
    df["Topic_Confidence"] = list(confidence)

    topic_info = topic_model.get_topic_info()
    label_map = dict(zip(topic_info["Topic"], topic_info["Name"]))
    df["Topic_Label"] = df["Topic"].map(label_map)

    return df, topic_model, embeddings, sbert_model
