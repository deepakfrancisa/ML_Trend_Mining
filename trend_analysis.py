"""
trend_analysis.py
Module 5: Trend Analysis

Analyzes year-wise topic growth, identifies emerging vs declining topics,
and produces a summary trend report.
"""

import pandas as pd


def yearwise_topic_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Pivot table: rows = Topic_Label, columns = Year, values = paper count."""
    pivot = (
        df[df["Topic"] != -1]  # drop outlier/noise topic (-1) from trend analysis
        .groupby(["Topic_Label", "Year"])
        .size()
        .reset_index(name="Count")
        .pivot(index="Topic_Label", columns="Year", values="Count")
        .fillna(0)
    )
    return pivot.sort_index(axis=1)


def topic_growth(pivot: pd.DataFrame) -> pd.DataFrame:
    """
    Compute growth rate between the first and last available year per topic.
    Positive => emerging, Negative => declining.
    """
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


if __name__ == "__main__":
    df = pd.read_csv("data/topics_dataset.csv")
    report = trend_report(df)
    report["growth_table"].to_csv("outputs/topic_growth.csv")
    print("Emerging topics:\n", report["emerging_topics"][["Growth", "Total_Papers"]])
    print("\nDeclining topics:\n", report["declining_topics"][["Growth", "Total_Papers"]])
