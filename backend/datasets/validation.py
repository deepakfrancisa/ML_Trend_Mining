"""
Dataset validation (Section 7/8 of the spec): file format, empty-file, missing
values, duplicates, encoding, required columns, and column auto-detection so the
platform isn't tied to one fixed CSV schema.
"""

import pandas as pd

TITLE_ALIASES = ["title", "paper_title", "papertitle", "article_title"]
ABSTRACT_ALIASES = ["abstract", "summary", "content", "clean_abstract", "description"]
YEAR_ALIASES = ["year", "published_year", "publication_year"]
DATE_ALIASES = ["published_date", "publication_date", "date", "pub_date"]
AUTHOR_ALIASES = ["authors", "author", "author_names"]
CATEGORY_ALIASES = ["category", "categories", "subject", "keywords", "field"]

ENCODINGS_TO_TRY = ["utf-8", "utf-8-sig", "latin1", "cp1252"]


def read_csv_any_encoding(file_path):
    """Try a sequence of encodings; return (dataframe, encoding_used) or (None, None)."""
    last_error = None
    for encoding in ENCODINGS_TO_TRY:
        try:
            df = pd.read_csv(file_path, encoding=encoding, low_memory=False)
            return df, encoding
        except (UnicodeDecodeError, pd.errors.ParserError) as exc:
            last_error = exc
            continue
    raise ValueError(f"Could not decode CSV with any supported encoding: {last_error}")


def run_dataset_validation(dataset):
    """Read the stored dataset file, auto-detect columns (respecting any already-set
    mapping), and populate the validation report fields on `dataset` in place.
    Shared by the upload flow and the arXiv collection job."""
    df, encoding = read_dataset_any_format(dataset.file.path)
    dataset.encoding_used = encoding
    dataset.available_columns = list(df.columns)

    auto = detect_columns(df.columns)
    mapping = {
        "title_column": dataset.title_column or auto["title_column"],
        "abstract_column": dataset.abstract_column or auto["abstract_column"],
        "year_column": dataset.year_column or auto["year_column"],
        "author_column": dataset.author_column or auto["author_column"],
        "category_column": dataset.category_column or auto["category_column"],
    }
    for key, value in mapping.items():
        setattr(dataset, key, value)

    if not mapping["title_column"] and not mapping["abstract_column"]:
        dataset.validation_status = "needs_mapping"
        dataset.validation_errors = [
            "Could not automatically identify a title or abstract column. "
            "Please map the columns manually."
        ]
        return dataset

    report = build_validation_report(df, mapping)
    dataset.total_records = report["total_records"]
    dataset.duplicate_records = report["duplicate_records"]
    dataset.missing_abstracts = report["missing_abstracts"]
    dataset.missing_titles = report["missing_titles"]
    dataset.missing_years = report["missing_years"]
    dataset.valid_records = report["valid_records"]
    dataset.validation_errors = report["errors"]
    dataset.validation_status = "invalid" if report["valid_records"] == 0 else "valid"
    return dataset


def read_dataset_any_format(file_path):
    """Like `read_csv_any_encoding`, but also supports .json files (arXiv-collected
    datasets may be saved as either .csv or .json)."""
    if str(file_path).lower().endswith(".json"):
        df = pd.read_json(file_path)
        return df, "utf-8"
    return read_csv_any_encoding(file_path)


def _find_column(columns, aliases):
    lower_map = {c.lower().strip(): c for c in columns}
    for alias in aliases:
        if alias in lower_map:
            return lower_map[alias]
    return None


def detect_columns(columns):
    """Best-effort auto-detection of title/abstract/year/author/category columns."""
    return {
        "title_column": _find_column(columns, TITLE_ALIASES),
        "abstract_column": _find_column(columns, ABSTRACT_ALIASES),
        "year_column": _find_column(columns, YEAR_ALIASES) or _find_column(columns, DATE_ALIASES),
        "author_column": _find_column(columns, AUTHOR_ALIASES),
        "category_column": _find_column(columns, CATEGORY_ALIASES),
    }


def build_validation_report(df: pd.DataFrame, mapping: dict):
    """
    Compute the validation report described in Section 7. `mapping` must contain
    at least a usable text column (title and/or abstract); returns a dict of
    stats plus a list of human-readable errors (empty list => dataset is usable).
    """
    errors = []
    total_records = len(df)

    if total_records == 0:
        errors.append("The uploaded file contains no data rows.")
        return {
            "total_records": 0, "duplicate_records": 0, "missing_abstracts": 0,
            "missing_titles": 0, "missing_years": 0, "valid_records": 0,
            "errors": errors,
        }

    title_col = mapping.get("title_column")
    abstract_col = mapping.get("abstract_column")
    year_col = mapping.get("year_column")

    if not title_col and not abstract_col:
        errors.append(
            "No title or abstract column could be identified. Please map the text "
            "column required for topic modeling."
        )
        return {
            "total_records": total_records, "duplicate_records": 0,
            "missing_abstracts": total_records, "missing_titles": total_records,
            "missing_years": total_records, "valid_records": 0, "errors": errors,
        }

    missing_titles = int(df[title_col].isna().sum()) if title_col else total_records
    missing_abstracts = int(df[abstract_col].isna().sum()) if abstract_col else total_records

    dedupe_col = title_col or abstract_col
    duplicate_records = int(df.duplicated(subset=[dedupe_col]).sum())

    missing_years = int(df[year_col].isna().sum()) if year_col else total_records

    text_col = abstract_col or title_col
    valid_mask = df[text_col].notna() & (df[text_col].astype(str).str.strip().str.len() > 0)
    if title_col and abstract_col:
        # need at least a non-empty title or abstract, and no exact duplicate row
        valid_mask = valid_mask | (df[title_col].notna() & (df[title_col].astype(str).str.strip().str.len() > 0))
    valid_mask = valid_mask & ~df.duplicated(subset=[dedupe_col])
    valid_records = int(valid_mask.sum())

    if valid_records == 0:
        errors.append("No usable records remain after removing empty/duplicate rows.")
    if not year_col:
        errors.append("No publication year/date column detected — trend analysis over time will be unavailable.")

    return {
        "total_records": total_records,
        "duplicate_records": duplicate_records,
        "missing_abstracts": missing_abstracts,
        "missing_titles": missing_titles,
        "missing_years": missing_years,
        "valid_records": valid_records,
        "errors": errors,
    }
