
import shutil
from pathlib import Path


IGNORED_DIRS = {
    "venv",
    ".venv",
    ".git",
    "__pycache__",
    "node_modules",
    ".idea"
}


def create_working_copy(source_path, destination_path):

    source_path = Path(source_path).resolve()
    destination_path = Path(destination_path).resolve()

    if not source_path.is_dir():
        raise NotADirectoryError(source_path)

    if source_path == destination_path or source_path in destination_path.parents:
        raise ValueError("Destination cannot be inside the source project.")

    if destination_path.exists():
        raise FileExistsError(
            f"Working copy already exists: {destination_path}. "
            "Choose another destination or handle the existing copy manually."
        )

    shutil.copytree(
        source_path,
        destination_path,
        ignore=shutil.ignore_patterns(*IGNORED_DIRS)
    )

    print(f"Working copy created: {destination_path}")

    return destination_path


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    working_copy = (
        project_root.parent /
        f"{project_root.name}_working_copy"
    )

    create_working_copy(
        project_root,
        working_copy
    )
