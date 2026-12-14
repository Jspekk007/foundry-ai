import subprocess
import sys
from pathlib import Path

from foundry_ai.features.knowledge import retrieval

API_ROOT = Path(__file__).resolve().parents[3]
RETRIEVAL_SCRIPT = API_ROOT / "src/foundry_ai/features/knowledge/retrieval.py"


def test_retrieval_module_imports_without_knowledge_extra() -> None:
    assert callable(retrieval.main)


def test_retrieval_reports_a_missing_store(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            str(RETRIEVAL_SCRIPT),
            "--query",
            "test query",
            "--db-path",
            str(tmp_path / "missing"),
            "--k",
            "1",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )

    assert result.returncode == 1
    assert "does not exist" in result.stderr
    assert "Traceback" not in result.stderr
