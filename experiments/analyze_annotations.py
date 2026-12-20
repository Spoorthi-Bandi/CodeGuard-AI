
import pandas as pd

df = pd.read_csv("data/processed/logchunks_annotations.csv")

print("DATASET SHAPE:", df.shape)

print("\nCATEGORY COUNTS:")
print(df["category"].value_counts().sort_index())

print("\nSAMPLE FAILURE CHUNKS BY CATEGORY:")

for category in sorted(df["category"].unique()):
    samples = df[df["category"] == category].head(3)

    print(f"\n{'=' * 60}")
    print(f"CATEGORY: {category}")
    print(f"{'=' * 60}")

    for _, row in samples.iterrows():
        print("\nBuild ID:", row["build_id"])
        print("Language:", row["language"])
        print("Keywords:", row["keywords"])
        print("Failure chunk:")
        print(str(row["failure_chunk"])[:700])
        print("-" * 40)
