"""
Module 6: Trend Analysis. Ported verbatim from the original prototype's
trend_analysis.py.
"""

import pandas as pd


def yearwise_topic_counts(df: pd.DataFrame) -> pd.DataFrame:
    pivot = (
        df[df["Topic"] != -1]
        .groupby(["Topic_Label", "Year"])
        .size()
        .reset_index(name="Count")
        .pivot(index="Topic_Label", columns="Year", values="Count")
        .fillna(0)
    )
    return pivot.sort_index(axis=1)


def topic_growth(pivot: pd.DataFrame) -> pd.DataFrame:
    years = sorted(pivot.columns)
    pivot = pivot.copy()

    if len(years) < 2:
        pivot["Growth"] = 0
    else:
        first_year, last_year = years[0], years[-1]
        pivot["Growth"] = pivot[last_year] - pivot[first_year]

    pivot["Total_Papers"] = pivot[years].sum(axis=1)
    return pivot.sort_values("Growth", ascending=False)


def emerging_and_declining(pivot_growth: pd.DataFrame, top_n: int = 10):
    emerging = pivot_growth.sort_values("Growth", ascending=False).head(top_n)
    declining = pivot_growth.sort_values("Growth", ascending=True).head(top_n)
    return emerging, declining


def trend_report(df: pd.DataFrame, top_n: int = 10):
    pivot = yearwise_topic_counts(df)
    pivot_growth = topic_growth(pivot)
    emerging, declining = emerging_and_declining(pivot_growth, top_n=top_n)
    return {
        "yearwise_counts": pivot,
        "growth_table": pivot_growth,
        "emerging_topics": emerging,
        "declining_topics": declining,
    }
