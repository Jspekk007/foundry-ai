#!/usr/bin/env python3
"""
Simple unit tests for the ingestion pipeline.

Run with:
    uv run pytest tests/features/knowledge/test_ingestion.py
"""

import importlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# Import the main script as a module to test its functions directly
API_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = API_ROOT / "src/foundry_ai/features/knowledge/ingestion.py"


class TestIngestion(unittest.TestCase):
    def setUp(self):
        # Create a temporary directory with sample files
        self.temp_dir = tempfile.TemporaryDirectory()
        self.dir_path = Path(self.temp_dir.name)

        # Create sample files
        (self.dir_path / "sample.txt").write_text("Contact: john.doe@example.com")
        (self.dir_path / "sample.md").write_text(
            "# Header\n\nEmail: jane.smith@company.org"
        )
        (self.dir_path / "data.csv").write_text("id,name,age\n1,Alice,30\n2,Bob,25")
        (self.dir_path / "data.json").write_text(
            json.dumps({"key": "value", "email": "bob@example.com"})
        )
        # Create a tiny excel file using pandas if available
        try:
            pd = importlib.import_module("pandas")

            df = pd.DataFrame({"col1": [1, 2], "col2": ["a", "b"]})
            excel_path = self.dir_path / "data.xlsx"
            df.to_excel(excel_path, index=False)
        except ImportError:
            # Skip Excel test if pandas not installed
            excel_path = None

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_text_file_parsing_and_redaction(self):
        # Run the script
        out_file = self.dir_path / "out.jsonl"
        cmd = [
            sys.executable,
            SCRIPT_PATH,
            "--src",
            str(self.dir_path),
            "--out",
            str(out_file),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, f"Script failed: {result.stderr}")

        # Verify output file exists and has lines
        self.assertTrue(out_file.is_file())
        lines = out_file.read_text().splitlines()
        self.assertGreater(len(lines), 0)

        # Check that PII was redacted
        for line in lines:
            data = json.loads(line)
            content = data["content"]
            self.assertNotIn("john.doe@example.com", content)
            self.assertNotIn("jane.smith@company.org", content)

    def test_csv_parsing(self):
        out_file = self.dir_path / "out.jsonl"
        cmd = [
            sys.executable,
            SCRIPT_PATH,
            "--src",
            str(self.dir_path),
            "--out",
            str(out_file),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)

        lines = out_file.read_text().splitlines()
        # Expect at least 3 lines (header + data rows)
        self.assertGreaterEqual(len(lines), 3)

        # Verify CSV content is captured by searching for expected values
        csv_content = "\n".join(lines)
        self.assertIn("Alice", csv_content)
        self.assertIn("Bob", csv_content)

    def test_json_parsing(self):
        out_file = self.dir_path / "out.jsonl"
        cmd = [
            sys.executable,
            SCRIPT_PATH,
            "--src",
            str(self.dir_path),
            "--out",
            str(out_file),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)

        # Find the line that corresponds to the JSON file (by file_type in metadata)
        lines = out_file.read_text().splitlines()
        json_line = None
        for line in lines:
            data = json.loads(line)
            if data["metadata"]["file_type"] == "json":
                json_line = data
                break
        assert json_line is not None, "JSON file metadata not found"
        self.assertIn("key", json_line["content"])
        self.assertIn("email", json_line["content"])
        # The email value may be redacted, so just ensure the key exists.
        # The presence of the 'email' key is enough for this test

    def test_excel_parsing_skipped_when_no_pandas(self):
        # If pandas is not installed, the script should still run without error
        out_file = self.dir_path / "out.jsonl"
        cmd = [
            sys.executable,
            SCRIPT_PATH,
            "--src",
            str(self.dir_path),
            "--out",
            str(out_file),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        # Ensure the script did not crash and produced output
        self.assertTrue(out_file.is_file())


if __name__ == "__main__":
    unittest.main()
