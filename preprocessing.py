"""
preprocessing.py
Module 2: Data Preprocessing
Cleans raw research paper abstracts collected from ArXiv (or the provided
trail_dataset.csv) and prepares them for embedding + topic modeling.
"""

import re
import pandas as pd
import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

# ---- one-time NLTK downloads (safe to call every run, cached after first) ----
for pkg in ["punkt", "punkt_tab", "stopwords", "wordnet", "omw-1.4"]:
    try:
        nltk.data.find(pkg)
    except LookupError:
        nltk.download(pkg, quiet=True)

STOPWORDS = set(stopwords.words("english"))
LEMMATIZER = WordNetLemmatizer()


def clean_text(text: str) -> str:
    """Lowercase, strip special chars/numbers, tokenize, remove stopwords, lemmatize."""
    if not isinstance(text, str):
        return ""
    text = text.lower()
    text = re.sub(r"http\S+|www\.\S+", " ", text)          # urls
    text = re.sub(r"\$.*?\$", " ", text)                     # latex math
    text = re.sub(r"[^a-z\s]", " ", text)                    # keep letters only
    text = re.sub(r"\s+", " ", text).strip()

    tokens = word_tokenize(text)
    tokens = [
        LEMMATIZER.lemmatize(tok)
        for tok in tokens
        if tok not in STOPWORDS and len(tok) > 2
    ]
    return " ".join(tokens)


def load_and_clean(csv_path: str) -> pd.DataFrame:
    """
    Load the raw dataset (columns expected: Title, Abstract, Authors,
    Published_Date, Year, Category) and return a cleaned dataframe with
    an added 'clean_text' column used for embeddings + topic modeling.
    """
    df = pd.read_csv(csv_path)

    # Module 2 processing steps -------------------------------------------------
    df = df.dropna(subset=["Title", "Abstract"])
    df = df.drop_duplicates(subset=["Title"])
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df = df.dropna(subset=["Year"])
    df["Year"] = df["Year"].astype(int)

    df["clean_abstract"] = df["Abstract"].apply(clean_text)
    df["clean_title"] = df["Title"].apply(clean_text)
    # combine title + abstract for richer semantic signal
    df["clean_text"] = (df["clean_title"] + " " + df["clean_abstract"]).str.strip()
    df = df[df["clean_text"].str.len() > 0].reset_index(drop=True)

    return df


if __name__ == "__main__":
    cleaned = load_and_clean("data/arxiv_threeyear.csv")
    cleaned.to_csv("data/cleaned_dataset.csv", index=False)
    print(f"Cleaned dataset saved: {cleaned.shape[0]} rows -> data/cleaned_dataset.csv")
