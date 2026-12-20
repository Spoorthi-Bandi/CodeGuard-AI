

from pathlib import Path

IGNORED_DIRS = {
    "venv",
    ".venv",
    ".git",
    "__pycache__",
    "node_modules",
    ".idea",
    "experiments",
    "datasets",
    "data"
}


def find_python_files(project_path):
    project_path = Path(project_path)

    python_files = []

    for file_path in project_path.rglob("*.py"):
        if any(part in IGNORED_DIRS for part in file_path.parts):
            continue

        python_files.append(file_path)

    return python_files


def read_source_file(file_path):
    file_path = Path(file_path)

    try:
        return file_path.read_text(encoding="utf-8")

    except (UnicodeDecodeError, OSError) as error:
        print(f"Could not read {file_path}: {error}")
        return None


if __name__ == "__main__":
    project_path = Path(__file__).resolve().parents[2]

    files = find_python_files(project_path)

    print("Python files found:", len(files))

    for file in files:
        print(f"\n--- {file.relative_to(project_path)} ---")

        content = read_source_file(file)

        if content is not None:
            print(content[:500])
