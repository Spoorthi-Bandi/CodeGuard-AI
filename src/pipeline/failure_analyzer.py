
from pathlib import Path
import ast
import json
import re

from src.log_parser.log_parser import (
    detect_status,
    extract_failure_details,
    extract_all_failure_details
)

from src.log_parser.source_analyzer import (
    find_python_files,
    read_source_file
)

from src.rag.knowledge_base import search_similar_failures
from src.llm.fix_generator import generate_fix
from src.validation.fix_validator import validate_fix


def find_test_file(details, project_path):
    """Locate the failed test file inside the project's tests directory."""

    tests_directory = (Path(project_path) / "tests").resolve()

    if not tests_directory.is_dir():
        return None

    file_path = details.get("file")

    if file_path:
        file_name = Path(str(file_path)).name

        if file_name.startswith("test_") and file_name.endswith(".py"):
            test_file = (tests_directory / file_name).resolve()

            if test_file.is_relative_to(tests_directory):
                if test_file.is_file():
                    return test_file

    failed_test = details.get("failed_test") or ""
    module_match = re.search(r"\(([^()]+)\)", failed_test)

    if module_match:
        module_parts = module_match.group(1).strip().split(".")

        if module_parts and module_parts[-1][:1].isupper():
            module_parts = module_parts[:-1]

        if module_parts:
            relative_path = Path(*module_parts).with_suffix(".py")
            test_file = (tests_directory / relative_path).resolve()

            if test_file.is_relative_to(tests_directory):
                if test_file.is_file():
                    return test_file

    return None


def get_test_code(test_file, failed_test):
    """Extract the complete failed test method."""

    content = read_source_file(test_file)

    if content is None:
        return None

    try:
        tree = ast.parse(content)
    except SyntaxError:
        return None

    test_method = failed_test.split(" ")[0]

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name == test_method:
                lines = content.splitlines()
                return "\n".join(
                    lines[node.lineno - 1:node.end_lineno]
                )

    return None


def get_test_location(test_file, failed_test):
    """Find the failed test method's location."""

    content = read_source_file(test_file)

    if content is None:
        return None

    try:
        tree = ast.parse(content)
    except SyntaxError:
        return None

    test_method = failed_test.split(" ")[0]

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name == test_method:
                return {
                    "file": str(test_file),
                    "line": node.lineno
                }

    return None


def get_called_functions(test_file, failed_test):
    """Extract application function calls from the failed test."""

    content = read_source_file(test_file)

    if content is None:
        return set()

    try:
        tree = ast.parse(content)
    except SyntaxError:
        return set()

    test_method = failed_test.split(" ")[0]
    called_functions = set()

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name == test_method:
                for child in ast.walk(node):
                    if isinstance(child, ast.Call):
                        if isinstance(child.func, ast.Name):
                            called_functions.add(child.func.id)

                        elif isinstance(child.func, ast.Attribute):
                            called_functions.add(child.func.attr)

                break

    ignored_functions = {
        "assertEqual",
        "assertNotEqual",
        "assertTrue",
        "assertFalse",
        "assertRaises",
        "assertIsNone",
        "assertIsNotNone",
        "assertIn",
        "assertNotIn"
    }

    return called_functions - ignored_functions


def find_relevant_source(function_names, project_path):
    """Find matching application functions using Python AST."""

    source_files = find_python_files(project_path)
    relevant_functions = []

    for file_path in source_files:
        if "tests" in file_path.parts:
            continue

        content = read_source_file(file_path)

        if content is None:
            continue

        try:
            tree = ast.parse(content)
        except SyntaxError:
            continue

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name in function_names:
                    lines = content.splitlines()

                    function_code = "\n".join(
                        lines[node.lineno - 1:node.end_lineno]
                    )

                    relevant_functions.append({
                        "file": str(file_path.relative_to(project_path)),
                        "function": node.name,
                        "code": function_code
                    })

    return relevant_functions


def analyze_single_failure(details, project_path):
    """Analyze one failure and generate its correction."""

    result = {
        "failure_details": details,
        "test_code": None,
        "relevant_code": [],
        "rag_results": [],
        "ai_analysis": None,
        "message": None
    }

    if not details.get("failed_test"):
        result["message"] = "Could not identify the failed test."
        return result

    test_file = find_test_file(details, project_path)

    if test_file is None:
        result["message"] = "Failed test file could not be located."
        return result

    test_code = get_test_code(
        test_file,
        details["failed_test"]
    )

    result["test_code"] = test_code
    details["test_code"] = test_code

    if not test_code:
        result["message"] = "Failed test method could not be extracted."
        return result

    test_location = get_test_location(
        test_file,
        details["failed_test"]
    )

    if test_location:
        if not details.get("file"):
            details["file"] = str(
                Path(test_location["file"]).relative_to(project_path)
            )

        if not details.get("line"):
            details["line"] = test_location["line"]

    called_functions = get_called_functions(
        test_file,
        details["failed_test"]
    )

    relevant_code = find_relevant_source(
        called_functions,
        project_path
    )

    result["relevant_code"] = relevant_code

    if not relevant_code:
        result["message"] = (
            "No matching application function was found."
        )
        return result

    query = (
        f"{details.get('error_type')}: "
        f"{details.get('error_message')}"
    )

    rag_results = search_similar_failures(
        query,
        n_results=2
    )

    result["rag_results"] = rag_results

    ai_result = generate_fix(
        details,
        relevant_code,
        json.dumps(rag_results, indent=4)
    )

    if not isinstance(ai_result, dict):
        result["message"] = "AI fix generation returned an invalid response."
        return result

    validation_result = validate_fix(
        test_code,
        ai_result.get("corrected_code", "")
    )

    ai_result["validation"] = validation_result

    result["ai_analysis"] = ai_result
    result["message"] = "Failure analysis completed."

    return result


def analyze_failure(log_text, project_path):
    """Analyze all identifiable failures in the supplied log."""

    project_path = Path(project_path).resolve()

    if not project_path.is_dir():
        raise NotADirectoryError(project_path)

    status = detect_status(log_text)

    if status != "FAILED":
        return {
            "pipeline_status": status,
            "message": "No failure detected.",
            "failure_details": None,
            "test_code": None,
            "relevant_code": [],
            "rag_results": [],
            "ai_analysis": None,
            "failures": [],
            "total_failures": 0
        }

    failures = extract_all_failure_details(log_text)

    if not failures:
        failures = [extract_failure_details(log_text)]

    analyzed_failures = []

    for index, details in enumerate(failures, start=1):
        analysis = analyze_single_failure(
            details,
            project_path
        )

        analysis["failure_id"] = f"F{index:02d}"
        analyzed_failures.append(analysis)

    first = analyzed_failures[0]

    return {
        "pipeline_status": "FAILED",
        "message": (
            f"Detected {len(analyzed_failures)} failure(s). "
            "Individual analysis completed."
        ),
        "failure_details": first["failure_details"],
        "test_code": first["test_code"],
        "relevant_code": first["relevant_code"],
        "rag_results": first["rag_results"],
        "ai_analysis": first["ai_analysis"],
        "failures": analyzed_failures,
        "total_failures": len(analyzed_failures)
    }
