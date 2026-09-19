"""
Module 7: Explainable AI. Ported verbatim from the original prototype's
xai_explain.py — trains a TF-IDF + Logistic Regression classifier to mimic
BERTopic's cluster assignments, then explains it with SHAP/LIME so we get
faithful, word-level explanations of "why does this paper belong to this topic".
"""

import numpy as np
import pandas as pd
import shap
from lime.lime_text import LimeTextExplainer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split


def train_explainer_classifier(df: pd.DataFrame, max_features: int = 3000, test_size: float = 0.2, random_state: int = 42):
    data = df[df["Topic"] != -1].copy()

    vectorizer = TfidfVectorizer(max_features=max_features)
    X = vectorizer.fit_transform(data["clean_text"])
    y = data["Topic"].astype(str)

    # Hold out a test split so we can report how faithfully this surrogate
    # classifier reproduces BERTopic's own cluster assignments.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    clf = LogisticRegression(max_iter=1000)
    clf.fit(X_train, y_train)
    accuracy = accuracy_score(y_test, clf.predict(X_test))

    # Refit on the full corpus so the classifier used for live SHAP/LIME
    # explanations has seen every document, not just the training split.
    clf.fit(X, y)

    return clf, vectorizer, data, accuracy


def explain_with_shap(clf, vectorizer, text: str, top_k: int = 10):
    X = vectorizer.transform([text])
    explainer = shap.LinearExplainer(clf, vectorizer.transform(vectorizer.get_feature_names_out()))
    shap_values = explainer.shap_values(X)

    feature_names = np.array(vectorizer.get_feature_names_out())
    pred_idx = clf.predict(X)[0]
    class_idx = list(clf.classes_).index(pred_idx)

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
    pipeline_predict = lambda texts: clf.predict_proba(vectorizer.transform(texts))

    explainer = LimeTextExplainer(class_names=class_names)
    exp = explainer.explain_instance(text, pipeline_predict, num_features=num_features, top_labels=1)
    label = exp.available_labels()[0]
    return exp.as_list(label=label)


def explain_paper(df: pd.DataFrame, row_index: int, clf, vectorizer):
    row = df.iloc[row_index]
    text = row["clean_text"]

    shap_words = explain_with_shap(clf, vectorizer, text)
    lime_words = explain_with_lime(clf, vectorizer, text, class_names=[str(c) for c in clf.classes_])

    return {
        "title": row["Title"],
        "assigned_topic": row["Topic_Label"],
        "confidence": row.get("Topic_Confidence", None),
        "shap_keywords": shap_words,
        "lime_keywords": lime_words,
    }
