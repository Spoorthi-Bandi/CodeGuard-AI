
from pathlib import Path

from src.pipeline.patch_builder import build_patched_file
from src.pipeline.diff_generator import generate_diff
from src.pipeline.patch_applier import apply_patch
from src.pipeline.test_runner import run_tests


def run_approval_workflow(
    project_path,
    file_name,
    function_name,
    corrected_function
):
    project_path = Path(project_path).resolve()
    target_file = (project_path / file_name).resolve()

    if not target_file.is_relative_to(project_path):
        raise ValueError("Invalid target file path.")

    if not target_file.is_file():
        raise FileNotFoundError(target_file)

    original_code = target_file.read_text(encoding="utf-8")

    # Step 1: Build the complete corrected file.
    corrected_code = build_patched_file(
        original_code,
        corrected_function,
        function_name
    )

    # Step 2: Generate and display the diff.
    diff = generate_diff(
        original_code,
        corrected_code,
        file_name
    )

    print("\n========== PROPOSED CODE CHANGES ==========")
    print(diff)

    # Step 3: Ask for approval.
    approval = input(
        "\nDo you approve this change? (yes/no): "
    ).strip().lower()

    approved = approval == "yes"

    # Step 4: Apply approved patch.
    result = apply_patch(
        project_path=project_path,
        file_name=file_name,
        corrected_code=corrected_code,
        expected_original_code=original_code,
        approved=approved
    )

    if not result:
        print("\nPatch rejected. Tests were not executed.")
        return

    print("\nPatch applied successfully.")

    # Step 5: Automatically run tests.
    print("\nRunning tests after applying the fix...")

    test_result = run_tests(project_path)

    # Step 6: Report final status.
    print("\n========== FINAL PIPELINE RESULT ==========")

    if test_result["status"] == "PASSED":
        print("Fix applied successfully.")
        print("All tests passed.")
    else:
        print("Fix was applied, but some tests failed.")
        print("Review the test output and proposed correction.")

    print("Pipeline status:", test_result["status"])


if __name__ == "__main__":

    PROJECT_ROOT = Path(__file__).resolve().parents[2]

    WORKING_COPY = (
        PROJECT_ROOT.parent
        / "CI-CD_pipeline_analyser_working_copy"
    )

    sample_fix = """def add_numbers(a, b):
    return a + b
"""

    run_approval_workflow(
        project_path=WORKING_COPY,
        file_name="src/sample_app.py",
        function_name="add_numbers",
        corrected_function=sample_fix
    )
