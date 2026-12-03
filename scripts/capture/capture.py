"""Run a real command and save it as recording evidence (prompt §39).

    python scripts/capture/capture.py --episode 02 --id inspector-tools-list -- <command...>

Writes episodes/<NN>-*/evidence/captures/<id>.json with: capture id, episode, git commit + nearest tag, command, cwd,
exit status, stdout, stderr (secrets REDACTED; local paths shown as <repo>, ~ and <tmp>), start/end UTC, duration, sha256 of the redacted output, changed files
(git status) and sanitisation status. The output is exactly what the process printed after redaction: nothing is
reconstructed or edited. A non-zero exit is recorded as-is (failure demonstrations are real failures).
The same JSON drives the terminal-replay renderer, which can only show what is in the file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src" / "python-client"))
from mcp_course_client.redact import redact  # noqa: E402


def git(*a: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True).stdout.strip()


def episode_dir(nn: str) -> Path:
    hits = sorted((REPO / "episodes").glob(f"{nn}-*"))
    if not hits:
        raise SystemExit(f"no episodes/{nn}-* folder")
    return hits[0]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--id", required=True)
    ap.add_argument("--cwd", default=str(REPO))
    ap.add_argument("--display", help="command as shown to the learner (default: the real command)")
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--stdin", help="file whose contents are sent to stdin")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    # CAPTURE_ID_SUFFIX (e.g. "-r3"): a recapture run records NEW ids beside the earlier evidence, never over it
    a.id += os.environ.get("CAPTURE_ID_SUFFIX", "")
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    # CAPTURE_REQUIRE_CLEAN=1 (recapture runs, review finding F-07): refuse BEFORE running anything if source files are
    # uncommitted, and never overwrite an existing capture (earlier evidence stays as it was recorded).
    if os.environ.get("CAPTURE_REQUIRE_CLEAN") == "1":
        dirty = [ln for ln in git("status", "--porcelain").splitlines() if ln.strip() and "/evidence/" not in ln]
        if dirty:
            raise SystemExit("CAPTURE_REQUIRE_CLEAN: uncommitted source files, commit first: " + ", ".join(dirty))
        if (episode_dir(a.episode) / "evidence" / "captures" / f"{a.id}.json").exists():
            raise SystemExit(f"CAPTURE_REQUIRE_CLEAN: capture {a.id} exists; use a new id (e.g. a run suffix)")
    t0, start = time.monotonic(), datetime.now(UTC)
    stdin = Path(a.stdin).read_text(encoding="utf-8") if a.stdin else None
    p = subprocess.run(cmd, cwd=a.cwd, capture_output=True, text=True, timeout=a.timeout, input=stdin,
                       env={**os.environ, "NO_COLOR": "1", "FORCE_COLOR": "0"})
    out, err = redact(p.stdout), redact(p.stderr)
    secrets_redacted = out != p.stdout or err != p.stderr
    # local paths reveal the machine's user name: show them as <repo> / ~ (the only other change ever made)
    import getpass
    user = getpass.getuser()

    def norm(s: str) -> str:
        s = s.replace(str(REPO), "<repo>").replace(str(Path.home()), "~")
        s = s.replace(os.environ.get("TMPDIR", "/nonexistent").rstrip("/"), "<tmp>")
        return s.replace(f"local:{user}", "local:<user>")
    out_n, err_n = norm(out), norm(err)
    # CAPTURE_MASK="<value>=<label>,...": identifiers that are not secrets but not the learner's business (e.g. the course
    # tenant id in protected resource metadata) are replaced by a visible label, and the capture says so.
    masks = [m.split("=", 1) for m in os.environ.get("CAPTURE_MASK", "").split(",") if "=" in m]
    out_m, err_m = out_n, err_n
    for value, label in masks:
        if value:
            out_m, err_m = out_m.replace(value, f"<{label}>"), err_m.replace(value, f"<{label}>")
    parts = (["SECRETS_REDACTED"] if secrets_redacted else []) + (["PATHS_NORMALISED"] if (out_n, err_n) != (out, err) else []) \
        + (["IDS_MASKED"] if (out_m, err_m) != (out_n, err_n) else [])
    out_n, err_n = out_m, err_m
    out, err = out_n, err_n
    sanitised = "+".join(parts) or "CLEAN_NO_CHANGES"
    rec = {
        "capture_id": f"ep{a.episode}-{a.id}",
        "episode": a.episode,
        "kind": "ACTUAL_EXECUTION",
        "git_commit": git("rev-parse", "--short", "HEAD"),
        "git_describe": git("describe", "--tags", "--always", "--dirty"),
        "command": norm(a.display or " ".join(cmd)),
        "cwd": os.path.relpath(a.cwd, REPO),
        "exit_status": p.returncode,
        "stdout": out,
        "stderr": err,
        "started_utc": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "duration_s": round(time.monotonic() - t0, 2),
        "output_sha256": hashlib.sha256((out + "\0" + err).encode()).hexdigest(),
        # evidence written during a capture run is not a source change, so it is excluded
        "changed_files": [line.split(maxsplit=1)[1] for line in git("status", "--porcelain").splitlines()
                          if line.strip() and "/evidence/" not in line],
        "sanitisation": sanitised,
        "machine": f"{os.uname().sysname} {os.uname().machine}",
    }
    d = episode_dir(a.episode) / "evidence" / "captures"
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"{a.id}.json"
    path.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    print(f"{rec['capture_id']}: exit {p.returncode} -> {path.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
