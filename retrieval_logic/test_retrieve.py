#!/usr/bin/env python3
"""
Simple test for the retrieval logic.

This test verifies that the retrieve script can be imported and run
without errors, and that basic functionality works.
"""

import unittest
from pathlib import Path
import subprocess
import sys


class TestRetrievalLogic(unittest.TestCase):
    def test_script_imports(self):
        """Verify that the retrieve script can be imported without errors."""
        try:
            from retrieval_logic import retrieve
            self.assertTrue(True)
        except Exception as e:
            self.fail(f"Failed to import retrieve script: {e}")

    def test_script_runs(self):
        """Verify that the script runs without crashing (basic check)."""
        # This is a lightweight test - we just ensure the script runs
        result = subprocess.run(
            [sys.executable, str(Path(__file__).parent / "retrieve.py"),
             "--query", "test query", "--db-path", str(Path(__file__).parent / "db"),
             "--k", "1"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        # We just check that it doesn't crash
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()