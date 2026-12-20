
import pandas as pd

# Load the CSV dataset
df = pd.read_csv("datasets/failure_samples.csv")

# Display the complete dataset
print("Dataset:")
print(df)

# Display the first five rows
print("\nFirst five rows:")
print(df.head())

# Check dataset dimensions
print("\nDataset shape:")
print(df.shape)

# Check column information
print("\nDataset information:")
print(df.info())

# Count samples in each category
print("\nCategory distribution:")
print(df["category"].value_counts())
