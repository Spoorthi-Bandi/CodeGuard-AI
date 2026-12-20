
import pandas as pd

file_path = (
    "datasets/raw/LogChunks/LogChunks/"
    "developer-crossvalidation.csv"
)

df = pd.read_csv(file_path, low_memory=False)

print("DATASET SHAPE:", df.shape)

print("\nCOLUMN NAMES:")
for column in df.columns:
    print("-", column)

print("\nFIRST FIVE ROWS:")
print(df.head().to_string(max_cols=10, max_colwidth=100))

print("\nVALIDATION-RELATED COLUMNS:")
for column in df.columns:
    if any(word in column.lower() for word in
           ["valid", "correct", "build_id"]):
        print("\nColumn:", column)
        print(df[column].value_counts(dropna=False).head(10))
