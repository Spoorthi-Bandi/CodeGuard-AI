
import tempfile
import unittest
import zipfile
from pathlib import Path

from src.pipeline.zip_handler import extract_project_zip


class TestZipHandler(unittest.TestCase):

    def test_valid_zip_extraction(self):

        with tempfile.TemporaryDirectory() as temp:

            temp_path = Path(temp)
            zip_path = temp_path / "sample.zip"
            destination = temp_path / "extracted"

            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr(
                    "src/sample.py",
                    "print('Hello World')"
                )

            result = extract_project_zip(zip_path, destination)

            extracted_file = result / "src" / "sample.py"

            self.assertTrue(extracted_file.exists())
            self.assertEqual(
                extracted_file.read_text(),
                "print('Hello World')"
            )

    def test_zip_path_traversal_rejected(self):

        with tempfile.TemporaryDirectory() as temp:

            temp_path = Path(temp)
            zip_path = temp_path / "malicious.zip"
            destination = temp_path / "extracted"

            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr(
                    "../outside.txt",
                    "malicious content"
                )

            with self.assertRaises(ValueError):
                extract_project_zip(zip_path, destination)

            self.assertFalse((temp_path / "outside.txt").exists())


if __name__ == "__main__":
    unittest.main()
