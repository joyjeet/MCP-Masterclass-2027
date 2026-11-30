"""Build the Azure Functions deployment package for Episode 6 (no Azure call; deterministic file list).

    python scripts/azure/package_functions.py            # -> dist/functions.zip

Contents: src/azure-functions/{function_app.py,host.json,requirements.txt}, the devops_core package, synthetic
sample-data/ and contracts/. The platform installs requirements.txt during a remote build. Nothing else is included:
no .venv, no local settings, no keys.
"""
from __future__ import annotations

import hashlib
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "dist" / "functions.zip"
FIXED_TIME = (2027, 1, 1, 0, 0, 0)  # reproducible archive


def files() -> list[tuple[Path, str]]:
    fx = REPO / "src" / "azure-functions"
    out = [(fx / n, n) for n in ("function_app.py", "identity.py", "capstone.py", "host.json", "requirements.txt")]
    ws = REPO / "src" / "table-store" / "workitem_store"
    out += [(p, f"workitem_store/{p.name}") for p in sorted(ws.glob("*.py"))]
    core = REPO / "src" / "python-server" / "devops_core"
    out += [(p, f"devops_core/{p.name}") for p in sorted(core.glob("*.py")) if p.name != "approval_cli.py"]  # human CLI: never deployed
    for top in ("sample-data", "contracts"):
        out += [(p, str(p.relative_to(REPO))) for p in sorted((REPO / top).rglob("*")) if p.is_file()]
    return out


def main() -> int:
    OUT.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for src, arc in files():
            info = zipfile.ZipInfo(arc, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o100644 << 16)  # regular file, rw-r--r--: without this Linux extracts mode 000 and the host cannot read host.json
            z.writestr(info, src.read_bytes())
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    print(f"{OUT.relative_to(REPO)} {len(files())} files sha256={digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
