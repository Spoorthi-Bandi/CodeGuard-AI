
import ast
import json
import operator
import re
import urllib.request
import urllib.error


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:1.5b"

ARITHMETIC_OPERATIONS = {
    "multiply": ("multiply", operator.mul, "*"),
    "multiplication": ("multiply", operator.mul, "*"),
    "add": ("add", operator.add, "+"),
    "addition": ("add", operator.add, "+"),
    "sum": ("add", operator.add, "+"),
    "subtract": ("subtract", operator.sub, "-"),
    "subtraction": ("subtract", operator.sub, "-"),
    "divide": ("divide", operator.truediv, "/"),
    "division": ("divide", operator.truediv, "/"),
}


def identify_operation(function_name):
    """Identify an arithmetic operation from a function name."""

    name = function_name.lower()

    for keyword, operation in ARITHMETIC_OPERATIONS.items():
        if re.search(rf"(^|_){keyword}($|_)", name):
            return operation

    return None


def extract_test_expectation(test_code):
    """Extract the function call and expected value from assertEqual."""

    if not test_code:
        return None

    try:
        tree = ast.parse(test_code)
    except SyntaxError:
        return None

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        if not isinstance(node.func, ast.Attribute):
            continue

        if node.func.attr != "assertEqual" or len(node.args) < 2:
            continue

        actual_expression = node.args[0]
        expected_expression = node.args[1]

        if not isinstance(actual_expression, ast.Call):
            continue

        if not isinstance(actual_expression.func, ast.Name):
            continue

        try:
            arguments = [
                ast.literal_eval(arg)
                for arg in actual_expression.args
            ]
            expected = ast.literal_eval(expected_expression)
        except (ValueError, TypeError):
            continue

        return {
            "function": actual_expression.func.id,
            "arguments": arguments,
            "expected": expected
        }

    return None


def deterministic_arithmetic_fix(test_code, relevant_code):
    """Safely repair simple, clearly identifiable arithmetic functions."""

    expectation = extract_test_expectation(test_code)

    if not expectation:
        return None

    function_name = expectation["function"]

    matching_source = next(
        (
            item for item in relevant_code
            if item.get("function") == function_name
        ),
        None
    )

    if not matching_source:
        return None

    operation_info = identify_operation(function_name)

    if not operation_info:
        return None

    operation_name, operation, symbol = operation_info
    arguments = expectation["arguments"]

    if len(arguments) != 2:
        return None

    if not all(
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        for value in arguments
    ):
        return None

    try:
        calculated = operation(arguments[0], arguments[1])
    except (ArithmeticError, TypeError):
        return None

    if calculated != expectation["expected"]:
        return None

    try:
        tree = ast.parse(matching_source["code"])
    except SyntaxError:
        return None

    function_node = next(
        (
            node for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == function_name
        ),
        None
    )

    if function_node is None or function_node.args.vararg:
        return None

    positional_args = (
        function_node.args.posonlyargs
        + function_node.args.args
    )

    if len(positional_args) != 2:
        return None

    if function_node.args.kwonlyargs:
        return None

    if function_node.args.defaults or any(
        default is not None
        for default in function_node.args.kw_defaults
    ):
        return None

    if function_node.args.kwarg:
        return None

    first_arg = positional_args[0].arg
    second_arg = positional_args[1].arg

    corrected_code = (
        f"def {function_name}({first_arg}, {second_arg}):\n"
        f"    return {first_arg} {symbol} {second_arg}"
    )

    return {
        "root_cause": (
            f"The {function_name} function uses an incorrect "
            f"arithmetic operation."
        ),
        "explanation": (
            f"The test calls {function_name}"
            f"({arguments[0]}, {arguments[1]}) and expects "
            f"{expectation['expected']}. The {operation_name} "
            f"operation produces that expected result."
        ),
        "corrected_code": corrected_code,
        "reason": (
            f"Replaced the incorrect operation with {operation_name} "
            "to satisfy the explicit test expectation."
        ),
        "generation_method": "deterministic_test_analysis"
    }


def generate_with_llm(error_details, relevant_code, rag_context):
    """Generate a correction using the local Ollama model."""

    test_code = error_details.get("test_code")

    prompt = f"""
You are a Python debugging assistant.

Fix the application function so that it satisfies the actual test.

FAILURE DETAILS:
{json.dumps(error_details, indent=2)}

FAILED TEST:
{test_code or "Unavailable"}

APPLICATION SOURCE:
{json.dumps(relevant_code, indent=2)}

SIMILAR FAILURES (SECONDARY EVIDENCE ONLY):
{rag_context}

STRICT RULES:

1. Read the actual test assertion carefully.
2. For assertEqual(actual, expected), the first argument is actual
   and the second argument is expected.
3. Preserve the explicit expected value.
4. Identify the function called by the assertion.
5. Understand its name, arguments and current implementation.
6. Never assume addition when the function requires multiplication.
7. Never let RAG suggestions override the actual test.
8. The explanation must agree with the corrected code.
9. Return the complete corrected function.
10. If the expected behavior is ambiguous, return an empty
    corrected_code string.

Return ONLY valid JSON with exactly these keys:

{{
    "root_cause": "Technical cause",
    "explanation": "What the test expects",
    "corrected_code": "Complete corrected function",
    "reason": "Why the correction works"
}}
"""

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0,
            "num_predict": 700
        }
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))

        parsed = json.loads(result.get("response", ""))

        required_keys = {
            "root_cause",
            "explanation",
            "corrected_code",
            "reason"
        }

        if not isinstance(parsed, dict):
            raise ValueError("Response must be a JSON object.")

        if not required_keys.issubset(parsed):
            raise ValueError("Response is missing required fields.")

        if not all(
            isinstance(parsed[key], str)
            for key in required_keys
        ):
            raise ValueError("All response fields must be strings.")

        parsed["generation_method"] = "local_llm"
        return parsed

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Could not connect to Ollama. Make sure Ollama is running."
        ) from error

    except (json.JSONDecodeError, ValueError) as error:
        raise RuntimeError(
            f"The LLM returned an invalid response: {error}"
        ) from error


def generate_fix(error_details, relevant_code, rag_context):
    """
    Generate a test-aware correction.

    Deterministic arithmetic analysis takes priority.
    Other failures use the local LLM.
    """

    test_code = (
        error_details.get("test_code")
        or error_details.get("failed_test_code")
    )

    deterministic_result = deterministic_arithmetic_fix(
        test_code,
        relevant_code
    )

    if deterministic_result:
        return deterministic_result

    return generate_with_llm(
        error_details,
        relevant_code,
        rag_context
    )


if __name__ == "__main__":

    sample_test = """
def test_multiply_numbers(self):
    self.assertEqual(multiply_numbers(4, 3), 12)
"""

    sample_source = [
        {
            "file": "app.py",
            "function": "multiply_numbers",
            "code": (
                "def multiply_numbers(a, b):\n"
                "    return a + b"
            )
        }
    ]

    result = deterministic_arithmetic_fix(
        sample_test,
        sample_source
    )

    print(json.dumps(result, indent=4))
