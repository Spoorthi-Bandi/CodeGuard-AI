
import ast
import textwrap


def validate_fix(test_code, corrected_code):
    """
    Perform basic validation of generated code against
    simple expected values in the failed test.
    """

    if not test_code or not corrected_code:
        return {
            "valid": False,
            "message": "Test code or corrected code is missing."
        }

    # Remove indentation from extracted test methods.
    test_code = textwrap.dedent(test_code).strip()
    corrected_code = textwrap.dedent(corrected_code).strip()

    try:
        test_tree = ast.parse(test_code)
        fix_tree = ast.parse(corrected_code)

    except (SyntaxError, IndentationError, ValueError):
        return {
            "valid": False,
            "message": (
                "Test code or generated correction has invalid Python syntax."
            )
        }

    # Extract expected values from assertEqual calls.
    expectations = []

    for node in ast.walk(test_tree):

        if isinstance(node, ast.Call):

            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "assertEqual"
                and len(node.args) >= 2
            ):

                expected = node.args[1]

                if isinstance(expected, ast.Constant):
                    expectations.append(expected.value)

    if not expectations:
        return {
            "valid": None,
            "message": "No supported expected value found."
        }

    # Inspect generated return statements.
    return_values = []

    for node in ast.walk(fix_tree):

        if isinstance(node, ast.Return):
            return_values.append(node.value)

    for expected in expectations:

        for value in return_values:

            if isinstance(value, ast.Constant):

                if value.value != expected:

                    return {
                        "valid": False,
                        "message": (
                            f"Generated code returns {value.value}, "
                            f"but the test expects {expected}."
                        )
                    }

    # Check explicit ZeroDivisionError raises.
    if 0 in expectations:

        for node in ast.walk(fix_tree):

            if isinstance(node, ast.Raise):

                if (
                    isinstance(node.exc, ast.Call)
                    and isinstance(node.exc.func, ast.Name)
                    and node.exc.func.id == "ZeroDivisionError"
                ):

                    return {
                        "valid": False,
                        "message": (
                            "Generated code raises ZeroDivisionError, "
                            "but the test expects a return value of 0."
                        )
                    }

    return {
        "valid": True,
        "message": "Basic test expectation validation passed."
    }
