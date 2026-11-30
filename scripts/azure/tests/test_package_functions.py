"""Offline checks for the Episode 6 deployment package (no Azure)."""
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]


def build() -> zipfile.ZipFile:
    subprocess.run([sys.executable, str(REPO / "scripts/azure/package_functions.py")], check=True, capture_output=True)
    return zipfile.ZipFile(REPO / "dist/functions.zip")


def test_every_entry_is_a_readable_regular_file():
    # Regression: entries without Unix mode bits extract as 000 on Linux -> "Access to the path host.json is denied"
    for info in build().infolist():
        mode = info.external_attr >> 16
        assert stat.S_ISREG(mode) and mode & 0o444 == 0o444, info.filename


def test_contents_are_exactly_the_runtime_files():
    names = set(build().namelist())
    assert {"function_app.py", "host.json", "requirements.txt", "devops_core/__init__.py"} <= names
    assert "devops_core/approval_cli.py" not in names            # the human approval CLI is never deployed
    assert not any(n.startswith((".venv", "local.settings")) or n.endswith((".sqlite", ".env")) for n in names)


def test_reproducible():
    a = (build(), (REPO / "dist/functions.zip").read_bytes())[1]
    b = (build(), (REPO / "dist/functions.zip").read_bytes())[1]
    assert a == b
