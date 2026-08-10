"""
arxiv_collector.py
Module 1: Data Collection

Fetches cs.LG papers from the ArXiv search API month-by-month.
Querying one month at a time keeps each request small (a few hundred
papers), which avoids HTTP 429 rate-limit errors that happen when
you try to pull thousands of papers in a single query.

Requires:  pip install arxiv

Usage:
    python arxiv_collector.py --start_year 2022 --end_year 2022 --out data/arxiv_2022.csv
    python arxiv_collector.py --start_year 2020 --end_year 2026 --out data/arxiv_multiyear.csv
"""

import argparse
import calendar
import time
import pandas as pd
import arxiv

PAGE_SIZE     = 100
DELAY_SECONDS = 5    # seconds between each page request within a month
MONTH_PAUSE   = 10   # seconds between month queries
YEAR_PAUSE    = 20   # seconds between year queries


def fetch_month(client: arxiv.Client, year: int, month: int) -> list:
    last_day = calendar.monthrange(year, month)[1]
    from_dt  = f"{year}{month:02d}010000"
    until_dt = f"{year}{month:02d}{last_day:02d}2359"

    query = f"cat:cs.LG AND submittedDate:[{from_dt} TO {until_dt}]"

    search = arxiv.Search(
        query=query,
        max_results=10000,
        sort_by=arxiv.SortCriterion.SubmittedDate,
        sort_order=arxiv.SortOrder.Descending,
    )

    records = []
    for result in client.results(search):
        records.append({
            "Title":          result.title.replace("\n", " ").strip(),
            "Abstract":       result.summary.replace("\n", " ").strip(),
            "Authors":        ", ".join(a.name for a in result.authors),
            "Published_Date": result.published.strftime("%Y-%m-%d"),
            "Year":           result.published.year,
            "Category":       result.primary_category,
            "URL":            result.entry_id,
        })
    return records


def fetch_year(client: arxiv.Client, year: int) -> list:
    year_records = []
    for month in range(1, 13):
        month_name = calendar.month_abbr[month]
        try:
            month_records = fetch_month(client, year, month)
            print(f"    {month_name} {year}: {len(month_records)} papers")
            year_records.extend(month_records)
        except Exception as e:
            print(f"    {month_name} {year}: FAILED ({e}) — skipping")
        time.sleep(MONTH_PAUSE)
    return year_records


def collect_all_years(start_year: int, end_year: int) -> pd.DataFrame:
    client = arxiv.Client(
        page_size=PAGE_SIZE,
        delay_seconds=DELAY_SECONDS,
        num_retries=5,
    )

    all_records = []
    for year in range(start_year, end_year + 1):
        print(f"\nYear {year}:")
        year_records = fetch_year(client, year)
        print(f"  => {len(year_records)} papers collected for {year}")
        all_records.extend(year_records)
        if year != end_year:
            print(f"  Pausing {YEAR_PAUSE}s before next year...")
            time.sleep(YEAR_PAUSE)

    df = pd.DataFrame(all_records)
    df = df.drop_duplicates(subset=["Title"]).reset_index(drop=True)
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start_year", type=int, default=2020)
    parser.add_argument("--end_year",   type=int, default=2026)
    parser.add_argument("--out",        type=str, default="data/arxiv_multiyear.csv")
    args = parser.parse_args()

    print(f"Fetching ALL cs.LG papers from {args.start_year} to {args.end_year}")
    print("Strategy: month-by-month queries (avoids 429 rate-limit issues)")
    print("Estimated time: ~5-8 minutes per year\n")

    df = collect_all_years(args.start_year, args.end_year)
    df.to_csv(args.out, index=False)

    print(f"\nTotal papers saved: {len(df)} -> {args.out}")
    print(df["Year"].value_counts().sort_index())