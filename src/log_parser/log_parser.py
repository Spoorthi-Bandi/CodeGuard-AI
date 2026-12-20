
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOG_FILE = PROJECT_ROOT / "data" / "logs" / "test_execution.log"


def read_log():
    if not LOG_FILE.exists():
        raise FileNotFoundError(f"Log file not found: {LOG_FILE}")

    return LOG_FILE.read_text(encoding="utf-8")


def detect_status(log_text):
    if re.search(
        r"^\s*(?:FAILED|FAIL:|ERROR:)",
        log_text,
        re.MULTILINE
    ):
        return "FAILED"

    if re.search(r"^\s*OK\s*$", log_text, re.MULTILINE):
        return "PASSED"

    return "UNKNOWN"


def _extract_error_type_and_message(block):
    patterns = [
        r"(?m)^\s*([A-Za-z_]\w*(?:Error|Exception)):\s*(.*?)\s*$",
        r"(?m)^\s*(AssertionError):\s*(.*?)\s*$"
    ]

    for pattern in patterns:
        match = re.search(pattern, block)

        if match:
            return match.group(1), match.group(2).strip()

    return None, None


def _extract_expected_actual(message):
    if not message:
        return None, None

    match = re.search(
        r"(.+?)\s*!=\s*(.+)",
        message
    )

    if match:
        return match.group(2).strip(), match.group(1).strip()

    return None, None


def _extract_traceback_locations(block):
    matches = re.findall(
        r'File "(.+?)", line (\d+)',
        block
    )

    return [
        {
            "file": file_path,
            "line": int(line_number)
        }
        for file_path, line_number in matches
    ]


def extract_all_failure_details(log_text):
    """
    Extract individual FAIL and ERROR sections from unittest output.

    This parser targets standard Python unittest failure reports.
    """

    failures = []

    header_pattern = re.compile(
        r"(?m)^\s*(FAIL|ERROR):\s*(.+?)\s*$"
    )

    headers = list(header_pattern.finditer(log_text))

    for index, header in enumerate(headers):
        start = header.start()

        if index + 1 < len(headers):
            end = headers[index + 1].start()
        else:
            end = len(log_text)

        block = log_text[start:end]

        failed_test = header.group(2).strip()

        error_type, error_message = (
            _extract_error_type_and_message(block)
        )

        locations = _extract_traceback_locations(block)

        expected, actual = _extract_expected_actual(
            error_message
        )

        failures.append({
            "failed_test": failed_test,
            "failure_kind": header.group(1),
            "error_type": error_type,
            "error_message": error_message,
            "expected": expected,
            "actual": actual,
            "file": locations[-1]["file"] if locations else None,
            "line": locations[-1]["line"] if locations else None,
            "traceback_locations": locations,
            "raw_failure_block": block.strip()
        })

    return failures


def extract_failure_details(log_text):
    """
    Backward-compatible function.
    Returns the first detected failure.
    """

    failures = extract_all_failure_details(log_text)

    if failures:
        first = failures[0]

        return {
            "failed_test": first["failed_test"],
            "error_type": first["error_type"],
            "error_message": first["error_message"],
            "expected": first["expected"],
            "actual": first["actual"],
            "file": first["file"],
            "line": first["line"]
        }

    return {
        "failed_test": None,
        "error_type": None,
        "error_message": None,
        "expected": None,
        "actual": None,
        "file": None,
        "line": None
    }


if __name__ == "__main__":
    log_text = read_log()

    status = detect_status(log_text)
    print("Pipeline status:", status)

    if status == "FAILED":
        failures = extract_all_failure_details(log_text)

        print(f"\nTotal failures detected: {len(failures)}")

        for index, failure in enumerate(failures, start=1):
            print(f"\nFailure {index}")

            for key, value in failure.items():
                if key != "raw_failure_block":
                    print(f"{key}: {value}")
