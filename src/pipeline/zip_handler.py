
import zipfile
from pathlib import Path, PurePosixPath
import shutil


MAX_FILES = 5000
MAX_TOTAL_SIZE = 100 * 1024 * 1024  # 100 MB
MAX_FILE_SIZE = 20 * 1024 * 1024   # 20 MB


def extract_project_zip(zip_path, destination):
    """
    Safely extract a ZIP project into a new destination directory.

    Rejects:
    - Path traversal
    - Absolute paths
    - Symbolic links
    - Excessive file counts
    - Excessive uncompressed sizes
    """

    zip_path = Path(zip_path).resolve()
    destination = Path(destination).resolve()

    if not zip_path.is_file():
        raise FileNotFoundError(f"ZIP file not found: {zip_path}")

    if destination.exists():
        raise FileExistsError(
            f"Destination already exists: {destination}"
        )

    destination.mkdir(parents=True)

    try:
        with zipfile.ZipFile(zip_path, "r") as archive:

            entries = archive.infolist()

            if len(entries) > MAX_FILES:
                raise ValueError("ZIP contains too many entries.")

            total_size = sum(item.file_size for item in entries)

            if total_size > MAX_TOTAL_SIZE:
                raise ValueError(
                    "ZIP exceeds the maximum uncompressed size of 100 MB."
                )

            for item in entries:

                # ZIP filenames conventionally use forward slashes.
                raw_name = item.filename.replace("\\", "/")
                relative_path = PurePosixPath(raw_name)

                # Reject absolute paths and Windows drive paths.
                if (
                    relative_path.is_absolute()
                    or not raw_name
                    or ":" in relative_path.parts[0]
                    or ".." in relative_path.parts
                ):
                    raise ValueError(
                        f"Unsafe ZIP entry: {item.filename}"
                    )

                # Reject symbolic links.
                unix_mode = item.external_attr >> 16

                if (unix_mode & 0o170000) == 0o120000:
                    raise ValueError(
                        f"Symbolic links are not allowed: {item.filename}"
                    )

                if item.file_size > MAX_FILE_SIZE:
                    raise ValueError(
                        f"File is too large: {item.filename}"
                    )

                target = (destination / Path(*relative_path.parts)).resolve()

                # Ensure the extracted file remains inside destination.
                if not target.is_relative_to(destination):
                    raise ValueError(
                        f"ZIP entry escapes destination: {item.filename}"
                    )

                if item.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue

                target.parent.mkdir(parents=True, exist_ok=True)

                # Stream the file rather than loading it all into memory.
                with archive.open(item, "r") as source:
                    with target.open("xb") as output:
                        shutil.copyfileobj(source, output)

        return destination

    except Exception:
        # Remove incomplete extraction if anything goes wrong.
        shutil.rmtree(destination, ignore_errors=True)
        raise
