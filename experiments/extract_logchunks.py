
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = PROJECT_ROOT / "datasets" / "raw" / "LogChunks" / "LogChunks"

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "logchunks_annotations.csv"


def extract_annotations():

    annotation_files = list(DATASET_DIR.rglob("build-failure-reason/**/*.xml"))

    if not annotation_files:
        annotation_files = [
            path for path in DATASET_DIR.rglob("*.xml")
            if "build-failure-reason" in str(path).lower()
        ]

    records = []
    category_counts = Counter()

    parsed_files = 0
    failed_files = 0

    for xml_file in annotation_files:
        try:
            root = ET.parse(xml_file).getroot()
            parsed_files += 1

            language = xml_file.parent.name
            repository = xml_file.stem

            for example in root.iter("Example"):

                log_path = (example.findtext("Log") or "").strip()
                keywords = (example.findtext("Keywords") or "").strip()
                category = (example.findtext("Category") or "").strip()
                chunk = (example.findtext("Chunk") or "").strip()

                if not chunk:
                    continue

                category_counts[category] += 1

                records.append({
                    "build_id": Path(log_path).stem if log_path else "",
                    "language": language,
                    "repository": repository,
                    "log_path": log_path,
                    "keywords": keywords,
                    "category": category,
                    "failure_chunk": chunk
                })

        except ET.ParseError as error:
            failed_files += 1
            print(f"XML parsing error: {xml_file}: {error}")

    fieldnames = [
        "build_id",
        "language",
        "repository",
        "log_path",
        "keywords",
        "category",
        "failure_chunk"
    ]

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    print("\nLOGCHUNKS EXTRACTION SUMMARY")
    print("----------------------------")
    print("XML files found:", len(annotation_files))
    print("XML files parsed:", parsed_files)
    print("XML parsing errors:", failed_files)
    print("Annotations extracted:", len(records))
    print("Category distribution:", dict(category_counts))
    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":
    extract_annotations()
