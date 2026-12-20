
import difflib


def generate_diff(original_code, corrected_code, file_name):

    original_lines = original_code.splitlines(
        keepends=True
    )

    corrected_lines = corrected_code.splitlines(
        keepends=True
    )

    diff = difflib.unified_diff(
        original_lines,
        corrected_lines,
        fromfile=f"original/{file_name}",
        tofile=f"proposed/{file_name}"
    )

    return "".join(diff)


if __name__ == "__main__":

    original = """def add_numbers(a, b):
    return a - b
"""

    corrected = """def add_numbers(a, b):
    return a + b
"""

    result = generate_diff(
        original,
        corrected,
        "sample_app.py"
    )

    print("\n--- PROPOSED CODE DIFF ---")
    print(result)
