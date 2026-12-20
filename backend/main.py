from pathlib import Path
from uuid import uuid4
from datetime import datetime, timedelta, timezone
import shutil
import traceback
import json
import re

from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel

from src.pipeline.failure_analyzer import analyze_failure
from src.pipeline.zip_handler import extract_project_zip
from src.pipeline.patch_builder import build_patched_file
from src.pipeline.diff_generator import generate_diff
from src.pipeline.patch_applier import apply_patch
from src.pipeline.docker_test_runner import run_tests_in_docker


app = FastAPI(
    title="AI Code Failure Analyzer",
    description="Privacy-preserving AI-powered code failure analysis and repair",
    version="6.0.0"
)

WORKSPACE = Path("C:/CodeGuard_Workspace")
COMPLETED_WORKSPACE = WORKSPACE / "completed"

MAX_ZIP_SIZE = 50 * 1024 * 1024
MAX_LOG_SIZE = 200000
ANALYSIS_TTL_MINUTES = 30
MAX_REPAIR_ATTEMPTS = 5

WORKSPACE.mkdir(parents=True, exist_ok=True)
COMPLETED_WORKSPACE.mkdir(parents=True, exist_ok=True)

pending_analyses = {}


class ApprovalRequest(BaseModel):
    approve: bool


# ==================================================
# HELPERS
# ==================================================

def new_expiry():
    return (
        datetime.now(timezone.utc)
        + timedelta(minutes=ANALYSIS_TTL_MINUTES)
    )


def cleanup_analysis(analysis_id):
    pending_analyses.pop(analysis_id, None)

    directory = WORKSPACE / analysis_id

    try:
        if directory.exists():
            shutil.rmtree(directory)
    except OSError:
        pass


def retain_working_copy(analysis_id, record):
    working_copy = Path(record["working_copy"])

    completed_directory = COMPLETED_WORKSPACE / analysis_id
    retained_copy = completed_directory / "working_copy"

    completed_directory.mkdir(parents=True, exist_ok=True)

    if working_copy.exists():
        if retained_copy.exists():
            shutil.rmtree(retained_copy)

        shutil.move(str(working_copy), str(retained_copy))

    report = {
        "analysis_id": analysis_id,
        "repair_iterations": record["repair_attempts"],
        "max_repair_iterations": MAX_REPAIR_ATTEMPTS,
        "repair_history": record["repair_history"],
        "final_status": record.get("final_status"),
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "working_copy": str(retained_copy)
    }

    (completed_directory / "repair_report.json").write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    pending_analyses.pop(analysis_id, None)

    temporary_directory = WORKSPACE / analysis_id

    if temporary_directory.exists():
        shutil.rmtree(temporary_directory)

    return str(retained_copy)


def cleanup_expired_analyses():
    now = datetime.now(timezone.utc)

    expired = [
        analysis_id
        for analysis_id, record in list(pending_analyses.items())
        if record.get("expires_at", now) <= now
    ]

    for analysis_id in expired:
        cleanup_analysis(analysis_id)


def save_upload(upload, destination, max_size=MAX_ZIP_SIZE):
    total_size = 0

    with destination.open("wb") as output:
        while True:
            chunk = upload.file.read(1024 * 1024)

            if not chunk:
                break

            total_size += len(chunk)

            if total_size > max_size:
                raise ValueError("Uploaded file exceeds the size limit.")

            output.write(chunk)


def find_project_root(extracted_path):
    extracted_path = Path(extracted_path).resolve()

    def is_project(folder):
        return (
            folder.is_dir()
            and (folder / "tests").is_dir()
            and (
                (folder / "src").is_dir()
                or any(folder.glob("*.py"))
            )
        )

    if is_project(extracted_path):
        return extracted_path

    candidates = [
        folder
        for folder in extracted_path.iterdir()
        if is_project(folder)
    ]

    if len(candidates) == 1:
        return candidates[0].resolve()

    raise ValueError(
        "Could not identify a unique Python project root."
    )


def get_failures(analysis):
    failures = analysis.get("failures", [])

    if failures:
        return failures

    if analysis.get("ai_analysis"):
        return [analysis]

    return []


def validate_analysis(analysis):
    ai_analysis = analysis.get("ai_analysis") or {}
    validation = ai_analysis.get("validation") or {}

    return validation.get("valid") is True


def get_active_record(analysis_id):
    cleanup_expired_analyses()

    record = pending_analyses.get(analysis_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Analysis not found. Upload and analyze again."
        )

    # Any activity keeps the session alive.
    record["expires_at"] = new_expiry()

    return record


def analyze_next_failures(log_text, working_copy):
    result = analyze_failure(
        log_text=log_text,
        project_path=working_copy
    )

    return get_failures(result), result


def parse_test_summary(logs):
    """Extract pass/fail counts and failing test names from pytest output."""
    logs = logs or ""

    failed_tests = sorted(set(re.findall(r"^FAILED\s+(\S+)", logs, re.M)))
    error_tests = sorted(set(re.findall(r"^ERROR\s+(\S+)", logs, re.M)))

    summary_line = ""
    for line in logs.splitlines():
        if re.search(r"\d+\s+(passed|failed|error)", line) and re.search(
            r"\bin\s+[\d.]+\s*s", line
        ):
            summary_line = line.strip(" =")

    counts = {"passed": 0, "failed": 0, "errors": 0}

    for number, label in re.findall(
        r"(\d+)\s+(passed|failed|errors?)", summary_line
    ):
        key = "errors" if label.startswith("error") else label
        counts[key] = int(number)

    # fall back to the FAILED/ERROR lines if no summary line was found
    if not summary_line:
        counts["failed"] = len(failed_tests)
        counts["errors"] = len(error_tests)

    return {
        **counts,
        "failed_tests": failed_tests + error_tests,
        "summary_line": summary_line
    }


def verify_applied_patches(record):
    """Read the working copy back and confirm each applied patch is in it."""
    working_copy = Path(record["working_copy"]).resolve()
    results = []

    for patch in record["patches"]:
        if patch["status"] != "APPLIED":
            continue

        try:
            content = (working_copy / patch["file_name"]).read_text(
                encoding="utf-8"
            )
            present = (
                " ".join(patch["corrected_function"].split())
                in " ".join(content.split())
            )
        except Exception:
            present = False

        results.append({
            "failure_id": patch["failure_id"],
            "file": patch["file_name"],
            "function": patch["function_name"],
            "found_in_working_copy": present
        })

    return results


def patch_counts(patches):
    return {
        "pending": sum(p["status"] == "PENDING" for p in patches),
        "applied": sum(p["status"] == "APPLIED" for p in patches),
        "rejected": sum(p["status"] == "REJECTED" for p in patches),
        "unavailable": sum(p["status"] == "UNAVAILABLE" for p in patches),
    }


def public_patch(patch):
    """The patch fields that are safe/useful to send to the UI."""
    return {
        "patch_number": patch["patch_number"],
        "failure_id": patch["failure_id"],
        "failure": patch["failure"],
        "file": patch["file_name"],
        "function": patch["function_name"],
        "diff": patch["diff"],
        "status": patch["status"],
        "reason": patch.get("reason")
    }


def build_patch_entry(index, failure, working_copy):
    """
    Build ONE independent patch for ONE failure.
    If a correction cannot be turned into a patch the entry is marked
    UNAVAILABLE (instead of blocking every other patch in the batch).
    """
    failure_id = failure.get("failure_id", f"F{index:02d}")

    entry = {
        "patch_number": index,
        "failure_id": failure_id,
        "failure": failure.get("failure_details"),
        "file_name": None,
        "function_name": None,
        "corrected_function": None,
        "diff": "",
        "status": "PENDING",
        "reason": None
    }

    def unavailable(reason):
        entry["status"] = "UNAVAILABLE"
        entry["reason"] = reason
        return entry

    if not validate_analysis(failure):
        return unavailable("The AI correction did not pass validation.")

    relevant_code = failure.get("relevant_code") or []
    ai_analysis = failure.get("ai_analysis") or {}

    if not relevant_code or not ai_analysis:
        return unavailable("No correction is available for this failure.")

    target = relevant_code[0]

    file_name = target.get("file")
    function_name = target.get("function")
    corrected_function = ai_analysis.get("corrected_code")

    if not file_name or not function_name or not corrected_function:
        return unavailable("Incomplete patch information.")

    target_file = (working_copy / file_name).resolve()

    if not target_file.is_relative_to(working_copy):
        return unavailable("Invalid target file path.")

    if not target_file.is_file():
        return unavailable(f"Source file not found: {file_name}")

    original = target_file.read_text(encoding="utf-8")

    try:
        after = build_patched_file(
            original,
            corrected_function,
            function_name
        )
    except Exception as error:
        return unavailable(f"Could not build the patch: {error}")

    entry["file_name"] = file_name
    entry["function_name"] = function_name
    entry["corrected_function"] = corrected_function
    entry["diff"] = generate_diff(original, after, file_name)

    return entry


# ==================================================
# BASIC ROUTES
# ==================================================

@app.get("/")
def home():
    cleanup_expired_analyses()

    return {
        "message": "AI Code Failure Analyzer Backend",
        "status": "running",
        "version": "6.0.0"
    }


@app.get("/health")
def health_check():
    cleanup_expired_analyses()
    return {"status": "healthy"}


# ==================================================
# STEP 1: ANALYZE
# ==================================================

@app.post("/analyze")
def analyze_log(
    project_zip: UploadFile = File(...),
    log_file: UploadFile = File(...)
):
    cleanup_expired_analyses()

    analysis_id = str(uuid4())
    directory = WORKSPACE / analysis_id

    try:
        if (
            not project_zip.filename
            or not project_zip.filename.lower().endswith(".zip")
        ):
            raise HTTPException(
                status_code=400,
                detail="Please upload a ZIP project."
            )

        if not log_file.filename:
            raise HTTPException(
                status_code=400,
                detail="Please upload a failure log."
            )

        directory.mkdir(parents=True)

        zip_path = directory / "uploaded_project.zip"
        save_upload(project_zip, zip_path)

        log_bytes = log_file.file.read(MAX_LOG_SIZE + 1)

        if len(log_bytes) > MAX_LOG_SIZE:
            raise HTTPException(
                status_code=400,
                detail="Failure log exceeds the maximum size."
            )

        log_text = log_bytes.decode("utf-8", errors="replace")

        if not log_text.strip():
            raise HTTPException(
                status_code=400,
                detail="Failure log is empty."
            )

        extracted_path = directory / "extracted"
        extract_project_zip(zip_path, extracted_path)

        uploaded_project = find_project_root(extracted_path)

        working_copy = directory / "working_copy"

        shutil.copytree(
            uploaded_project,
            working_copy,
            ignore=shutil.ignore_patterns(
                ".git",
                "venv",
                ".venv",
                "__pycache__",
                "node_modules"
            )
        )

        result = analyze_failure(
            log_text=log_text,
            project_path=working_copy
        )

        failures = get_failures(result)

        if not failures:
            raise HTTPException(
                status_code=422,
                detail="No analyzable failures were detected."
            )

        pending_analyses[analysis_id] = {
            "analysis": result,
            "current_failures": failures,
            "working_copy": working_copy,
            "patches": [],
            "testing": False,
            "repair_attempts": 0,
            "repair_history": [],
            "final_status": "AWAITING_PATCH_PREVIEW",
            "expires_at": new_expiry()
        }

        return {
            "analysis_id": analysis_id,
            "analysis": result,
            "total_failures": len(failures),
            "current_failures": failures,
            "current_failure": failures[0],
            "repair_attempts": 0,
            "max_repair_attempts": MAX_REPAIR_ATTEMPTS,
            "message": (
                f"{len(failures)} failure(s) detected. "
                "Generate patches for this iteration."
            )
        }

    except HTTPException:
        cleanup_analysis(analysis_id)
        raise

    except ValueError as error:
        cleanup_analysis(analysis_id)
        raise HTTPException(status_code=400, detail=str(error))

    except Exception as error:
        print("\n========== ANALYSIS ERROR ==========")
        print(error)
        traceback.print_exc()
        cleanup_analysis(analysis_id)

        raise HTTPException(
            status_code=500,
            detail="An internal analysis error occurred."
        )


# ==================================================
# STEP 2: GENERATE ONE PATCH PER FAILURE
# ==================================================

@app.post("/patch-preview/{analysis_id}")
def create_patch_preview(analysis_id: str):
    record = get_active_record(analysis_id)

    if record["testing"]:
        raise HTTPException(
            status_code=409,
            detail="Tests are currently running."
        )

    if record["patches"]:
        raise HTTPException(
            status_code=409,
            detail="Patches already exist for this iteration."
        )

    if record["repair_attempts"] >= MAX_REPAIR_ATTEMPTS:
        raise HTTPException(
            status_code=409,
            detail="Maximum repair iterations reached."
        )

    working_copy = Path(record["working_copy"]).resolve()

    # Every failure gets its own independent patch.
    patches = [
        build_patch_entry(index, failure, working_copy)
        for index, failure in enumerate(
            record["current_failures"], start=1
        )
    ]

    record["patches"] = patches

    return {
        "analysis_id": analysis_id,
        "iteration": record["repair_attempts"] + 1,
        "total_patches": len(patches),
        "patches": [public_patch(p) for p in patches],
        "counts": patch_counts(patches),
        "message": (
            f"{len(patches)} patch(es) generated. "
            "Approve or reject each patch individually."
        )
    }


# ==================================================
# STEP 3: APPROVE / REJECT A SINGLE PATCH
# Approving applies it to the working copy straight away.
# ==================================================

@app.post("/patch-decision/{analysis_id}/{patch_number}")
def decide_patch(
    analysis_id: str,
    patch_number: int,
    request: ApprovalRequest
):
    record = get_active_record(analysis_id)

    if record["testing"]:
        raise HTTPException(
            status_code=409,
            detail="Tests are currently running."
        )

    patch = next(
        (p for p in record["patches"]
         if p["patch_number"] == patch_number),
        None
    )

    if patch is None:
        raise HTTPException(
            status_code=404,
            detail="Patch not found for this iteration."
        )

    if patch["status"] != "PENDING":
        raise HTTPException(
            status_code=409,
            detail=f"Patch already {patch['status'].lower()}."
        )

    iteration = record["repair_attempts"] + 1

    if request.approve:
        working_copy = Path(record["working_copy"]).resolve()
        target_file = (working_copy / patch["file_name"]).resolve()

        if not target_file.is_relative_to(working_copy):
            raise HTTPException(
                status_code=400,
                detail="Invalid target file path."
            )

        try:
            # Rebuild against the CURRENT file, so a patch approved earlier
            # in the same file is never overwritten.
            current = target_file.read_text(encoding="utf-8")

            after = build_patched_file(
                current,
                patch["corrected_function"],
                patch["function_name"]
            )
        except Exception as error:
            raise HTTPException(
                status_code=422,
                detail=f"Could not build the patch: {error}"
            )

        diff = generate_diff(current, after, patch["file_name"])

        try:
            applied = apply_patch(
                project_path=working_copy,
                file_name=patch["file_name"],
                corrected_code=after,
                expected_original_code=current,
                approved=True
            )
        except Exception as error:
            traceback.print_exc()
            raise HTTPException(
                status_code=500,
                detail=f"Patch could not be applied: {error}"
            )

        if not applied:
            raise HTTPException(
                status_code=500,
                detail=f"Could not apply patch {patch_number}."
            )

        patch["status"] = "APPLIED"
        patch["diff"] = diff

    else:
        patch["status"] = "REJECTED"

    record["repair_history"].append({
        "iteration": iteration,
        "patch_number": patch["patch_number"],
        "failure_id": patch["failure_id"],
        "file": patch["file_name"],
        "function": patch["function_name"],
        "diff": patch["diff"],
        "status": patch["status"]
    })

    counts = patch_counts(record["patches"])
    all_decided = counts["pending"] == 0

    return {
        "patch_number": patch_number,
        "status": patch["status"],
        "diff": patch["diff"],
        "counts": counts,
        "all_decided": all_decided,
        "ready_for_tests": all_decided and counts["applied"] > 0,
        "message": (
            "Patch applied to the working copy."
            if patch["status"] == "APPLIED"
            else "Patch rejected. It was not applied."
        )
    }


# ==================================================
# STEP 4: RUN DOCKER TESTS ON THE PATCHED WORKING COPY
# ==================================================

@app.post("/run-tests/{analysis_id}")
def run_tests(analysis_id: str):
    record = get_active_record(analysis_id)

    patches = record["patches"]

    if not patches:
        raise HTTPException(
            status_code=400,
            detail="Generate patches first."
        )

    counts = patch_counts(patches)

    if counts["pending"] > 0:
        raise HTTPException(
            status_code=409,
            detail="Approve or reject every patch before testing."
        )

    if counts["applied"] == 0:
        raise HTTPException(
            status_code=400,
            detail="No patch was applied, so there is nothing to test."
        )

    if record["testing"]:
        raise HTTPException(
            status_code=409,
            detail="Tests are already running."
        )

    working_copy = Path(record["working_copy"])
    verification = verify_applied_patches(record)
    record["testing"] = True

    try:
        record["repair_attempts"] += 1

        try:
            test_result = run_tests_in_docker(working_copy)
        except Exception as error:
            test_result = {
                "status": "ERROR",
                "exit_code": None,
                "logs": str(error)
            }

        for history in record["repair_history"]:
            if (
                history["iteration"] == record["repair_attempts"]
                and history["status"] == "APPLIED"
            ):
                history["test_status"] = test_result["status"]
                history["test_exit_code"] = test_result.get("exit_code")

        base = {
            "repair_attempts": record["repair_attempts"],
            "max_repair_attempts": MAX_REPAIR_ATTEMPTS,
            "test_result": test_result,
            "test_summary": parse_test_summary(test_result.get("logs")),
            "patch_verification": verification
        }

        # ---- everything passes -------------------------------------
        if test_result["status"] == "PASSED":
            record["final_status"] = "ALL_TESTS_PASSED"
            retained_path = retain_working_copy(analysis_id, record)

            return {
                **base,
                "status": "ALL_TESTS_PASSED",
                "message": "All tests passed. Repair completed.",
                "repair_history": record["repair_history"],
                "working_copy": retained_path
            }

        # ---- Docker problem ----------------------------------------
        if test_result["status"] in ("TIMEOUT", "ERROR"):
            record["final_status"] = (
                "TEST_TIMEOUT"
                if test_result["status"] == "TIMEOUT"
                else "TEST_EXECUTION_ERROR"
            )
            retained_path = retain_working_copy(analysis_id, record)

            return {
                **base,
                "status": record["final_status"],
                "message": "Docker tests could not be completed.",
                "working_copy": retained_path
            }

        # ---- out of attempts ---------------------------------------
        if record["repair_attempts"] >= MAX_REPAIR_ATTEMPTS:
            record["final_status"] = "MAX_REPAIR_ATTEMPTS_REACHED"
            retained_path = retain_working_copy(analysis_id, record)

            return {
                **base,
                "status": "MAX_REPAIR_ATTEMPTS_REACHED",
                "message": "Maximum repair iterations reached.",
                "working_copy": retained_path
            }

        # ---- tests still fail: analyse the new errors --------------
        next_failures, new_analysis = analyze_next_failures(
            test_result["logs"],
            working_copy
        )

        if not next_failures:
            record["final_status"] = "FAILURES_NOT_IDENTIFIED"
            retained_path = retain_working_copy(analysis_id, record)

            return {
                **base,
                "status": "FAILURES_NOT_IDENTIFIED",
                "message": (
                    "Tests failed, but no analyzable failures "
                    "were identified."
                ),
                "working_copy": retained_path
            }

        record["analysis"] = new_analysis
        record["current_failures"] = next_failures
        record["patches"] = []
        record["final_status"] = "AWAITING_PATCH_PREVIEW"

        return {
            **base,
            "status": "NEXT_FAILURE_READY",
            "message": (
                f"Tests still fail. {len(next_failures)} failure(s) "
                "detected. Generate patches for the next iteration."
            ),
            "iteration": record["repair_attempts"] + 1,
            "total_failures": len(next_failures),
            "next_failures": next_failures,
            "next_failure": next_failures[0],
            "analysis": new_analysis
        }

    except HTTPException:
        raise

    except Exception as error:
        print("\n========== TEST RUN ERROR ==========")
        print(error)
        traceback.print_exc()
        print("====================================\n")

        raise HTTPException(
            status_code=500,
            detail=f"Test run failed: {error}"
        )

    finally:
        record["testing"] = False


# ==================================================
# SESSION STATE / FINISH
# ==================================================

@app.get("/status/{analysis_id}")
def get_status(analysis_id: str):
    """Lets the UI recover its view after a timeout or page refresh."""
    record = get_active_record(analysis_id)

    return {
        "analysis_id": analysis_id,
        "repair_attempts": record["repair_attempts"],
        "max_repair_attempts": MAX_REPAIR_ATTEMPTS,
        "testing": record["testing"],
        "final_status": record.get("final_status"),
        "patches": [public_patch(p) for p in record["patches"]],
        "counts": patch_counts(record["patches"])
    }


@app.post("/finish/{analysis_id}")
def finish_session(analysis_id: str):
    """End the session and keep the working copy with applied patches."""
    record = get_active_record(analysis_id)

    if record["testing"]:
        raise HTTPException(
            status_code=409,
            detail="Tests are currently running."
        )

    record["final_status"] = "SESSION_FINISHED_BY_USER"
    retained_path = retain_working_copy(analysis_id, record)

    return {
        "status": "SESSION_FINISHED",
        "message": "Session finished. The working copy was retained.",
        "repair_attempts": record["repair_attempts"],
        "working_copy": retained_path
    }