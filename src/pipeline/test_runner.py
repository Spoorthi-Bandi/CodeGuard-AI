
import subprocess
import sys
from pathlib import Path


def run_tests(project_path):

    project_path = Path(project_path).resolve()
    test_directory = project_path / "tests"

    if not test_directory.is_dir():
        raise FileNotFoundError(
            f"Tests directory not found: {test_directory}"
        )

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-v"
        ],
        cwd=project_path,
        capture_output=True,
        text=True,
        timeout=120
    )

    logs = result.stdout + result.stderr

    print("\n========== TEST EXECUTION RESULT ==========")
    print(logs)
    print("Exit code:", result.returncode)

    if result.returncode == 0:
        print("\nAll tests passed.")
    else:
        print("\nSome tests failed.")

    return {
        "status": "PASSED" if result.returncode == 0 else "FAILED",
        "exit_code": result.returncode,
        "logs": logs
    }


if __name__ == "__main__":

    PROJECT_ROOT = Path(__file__).resolve().parents[2]

    WORKING_COPY = (
        PROJECT_ROOT.parent
        / "CI-CD_pipeline_analyser_working_copy"
    )

    run_tests(WORKING_COPY)
