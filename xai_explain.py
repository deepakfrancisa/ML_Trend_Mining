"""
xai_explain.py
Module 6: Explainable AI

BERTopic's clustering itself isn't directly SHAP/LIME-explainable (it isn't a
classifier), so the standard approach -- used here -- is:
  1. Train a simple interpretable-ready classifier (TF-IDF + Logistic
     Regression) to predict each paper's BERTopic topic label.
  2. Use SHAP (TreeExplainer-free, model-agnostic KernelExplainer/Linear
     explainer) and LIME (LimeTextExplainer) on THAT classifier to explain
     which words push a paper towards its assigned topic.

This gives faithful, word-level explanations for "why does this paper belong
to this topic" as required by the synopsis.
"""

import numpy as np
import pandas as pd
import shap
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from lime.lime_text import LimeTextExplainer


def train_explainer_classifier(df: pd.DataFrame, max_features: int = 3000):
    """Train TF-IDF + Logistic Regression to mimic BERTopic's topic assignment."""
    data = df[df["Topic"] != -1].copy()  # exclude outlier topic

    vectorizer = TfidfVectorizer(max_features=max_features)
    X = vectorizer.fit_transform(data["clean_text"])
    y = data["Topic"].astype(str)

    clf = LogisticRegression(max_iter=1000)
    clf.fit(X, y)

    return clf, vectorizer, data


def explain_with_shap(clf, vectorizer, text: str, top_k: int = 10):
    """Return top contributing keywords for the predicted class using SHAP LinearExplainer."""
    X = vectorizer.transform([text])
    explainer = shap.LinearExplainer(clf, vectorizer.transform(vectorizer.get_feature_names_out()))
    shap_values = explainer.shap_values(X)

    feature_names = np.array(vectorizer.get_feature_names_out())
    pred_idx = clf.predict(X)[0]
    class_idx = list(clf.classes_).index(pred_idx)

    # Normalize to a flat 1D array of per-feature SHAP values for the
    # predicted class, regardless of which SHAP version/format we got back:
    #   - list of (n_samples, n_features) arrays, one per class
    #   - ndarray of shape (n_samples, n_features, n_classes)
    #   - ndarray of shape (n_samples, n_features) for binary classification
    if isinstance(shap_values, list):
        vals = np.asarray(shap_values[class_idx])[0]
    else:
        shap_values = np.asarray(shap_values)
        if shap_values.ndim == 3:
            vals = shap_values[0, :, class_idx]
        else:
            vals = shap_values[0]

    vals = np.ravel(vals).astype(float)
    top_indices = np.argsort(np.abs(vals))[::-1][:top_k]

    return [(feature_names[i], float(vals[i])) for i in top_indices]


def explain_with_lime(clf, vectorizer, text: str, class_names, num_features: int = 10):
    """Return LIME's local explanation (word, weight) for a single paper."""
    pipeline_predict = lambda texts: clf.predict_proba(vectorizer.transform(texts))

    explainer = LimeTextExplainer(class_names=class_names)
    exp = explainer.explain_instance(
        text, pipeline_predict, num_features=num_features, top_labels=1
    )
    label = exp.available_labels()[0]
    return exp.as_list(label=label)


def explain_paper(df: pd.DataFrame, row_index: int, clf, vectorizer):
    """
    Convenience wrapper used by the Streamlit dashboard:
    returns SHAP + LIME explanations + confidence for one paper.
    """
    row = df.iloc[row_index]
    text = row["clean_text"]

    shap_words = explain_with_shap(clf, vectorizer, text)
    lime_words = explain_with_lime(
        clf, vectorizer, text, class_names=[str(c) for c in clf.classes_]
    )

    return {
        "title": row["Title"],
        "assigned_topic": row["Topic_Label"],
        "confidence": row.get("Topic_Confidence", None),
        "shap_keywords": shap_words,
        "lime_keywords": lime_words,
    }


if __name__ == "__main__":
    df = pd.read_csv("data/topics_dataset.csv")
    clf, vectorizer, train_df = train_explainer_classifier(df)

    result = explain_paper(df, row_index=0, clf=clf, vectorizer=vectorizer)
    print("Title:", result["title"])
    print("Assigned topic:", result["assigned_topic"])
    print("Confidence:", result["confidence"])
    print("SHAP keywords:", result["shap_keywords"])
    print("LIME keywords:", result["lime_keywords"])
