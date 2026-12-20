
from pathlib import Path


def apply_patch(
    project_path,
    file_name,
    corrected_code,
    expected_original_code,
    approved=False
):
    if not approved:
        print("Patch rejected. No changes made.")
        return False

    project_path = Path(project_path).resolve()
    target_file = (project_path / file_name).resolve()

    if not target_file.is_relative_to(project_path):
        raise ValueError("Invalid target file path.")

    if not target_file.is_file():
        raise FileNotFoundError(target_file)

    current_code = target_file.read_text(encoding="utf-8")

    # Prevent applying a stale patch.
    if current_code != expected_original_code:
        raise RuntimeError(
            "File changed after patch generation. Generate the patch again."
        )

    # Validate the corrected Python file before writing.
    import ast
    ast.parse(corrected_code)

    target_file.write_text(
        corrected_code,
        encoding="utf-8"
    )

    print(f"Approved patch applied to: {target_file}")
    return True
