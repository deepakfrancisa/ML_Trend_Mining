"""
Module 3: Data Preprocessing (Full Stack Development Prompt section 11 /
synopsis Module 3). Ported from the original prototype's preprocessing.py,
parameterized so it works with any user-mapped title/abstract/year columns
instead of a fixed schema.
"""

import re

import nltk
import pandas as pd
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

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
    text = re.sub(r"http\S+|www\.\S+", " ", text)
    text = re.sub(r"\$.*?\$", " ", text)
    text = re.sub(r"[^a-z\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    tokens = word_tokenize(text)
    tokens = [
        LEMMATIZER.lemmatize(tok)
        for tok in tokens
        if tok not in STOPWORDS and len(tok) > 2
    ]
    return " ".join(tokens)


def load_and_clean(
    df: pd.DataFrame,
    title_col: str | None = None,
    abstract_col: str | None = None,
    year_col: str | None = None,
) -> pd.DataFrame:
    """
    Normalize a user-mapped dataframe to standard Title/Abstract/Year columns,
    then clean + tokenize text for embeddings + topic modeling.
    """
    df = df.copy()
    rename_map = {}
    if title_col and title_col in df.columns:
        rename_map[title_col] = "Title"
    if abstract_col and abstract_col in df.columns:
        rename_map[abstract_col] = "Abstract"
    if year_col and year_col in df.columns:
        rename_map[year_col] = "Year"
    df = df.rename(columns=rename_map)

    if "Title" not in df.columns:
        df["Title"] = ""
    if "Abstract" not in df.columns:
        df["Abstract"] = ""

    df = df.dropna(subset=["Title", "Abstract"], how="all")
    df = df.drop_duplicates(subset=["Title"])

    if "Year" in df.columns:
        df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
        df = df.dropna(subset=["Year"])
        df["Year"] = df["Year"].astype(int)
    else:
        df["Year"] = 0

    df["clean_abstract"] = df["Abstract"].apply(clean_text)
    df["clean_title"] = df["Title"].apply(clean_text)
    df["clean_text"] = (df["clean_title"] + " " + df["clean_abstract"]).str.strip()
    df = df[df["clean_text"].str.len() > 0].reset_index(drop=True)

    return df
