
import pandas as pd

FILES = {
    2022: "data/arxiv_2022.csv",
    2023: "data/arxiv_2023.csv",
    2024: "data/arxiv_2024.csv",
}

SAMPLE_PER_YEAR = 15000

dfs = []
for year, filepath in FILES.items():
    df = pd.read_csv(filepath)
    original_count = len(df)

    if len(df) > SAMPLE_PER_YEAR:
        df = df.sample(n=SAMPLE_PER_YEAR, random_state=42)
        print(f"{year}: {original_count} total papers -> sampled {len(df)}")
    else:
        print(f"{year}: {original_count} total papers (used all — less than {SAMPLE_PER_YEAR})")

    dfs.append(df)

combined = pd.concat(dfs, ignore_index=True)
combined = combined.drop_duplicates(subset=["Title"]).reset_index(drop=True)
combined.to_csv("data/arxiv_threeyear.csv", index=False)

print(f"\nFinal combined dataset: {len(combined)} papers")
print("Year distribution:")
print(combined["Year"].value_counts().sort_index())
print("\nSaved -> data/arxiv_multiyear.csv")
print("Next step: python preprocessing.py")