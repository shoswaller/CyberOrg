#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///

# ─── How to run ───
# 1. Install uv (if not installed):
#      curl -LsSf https://astral.sh/uv/install.sh | sh
# 2. Run directly (no venv, no pip install needed):
#      uv run scripts/smoke_package.py dist/CyberOrg-v1.3.0-windows-x64.zip
# 3. Or make executable and run:
#      chmod +x scripts/smoke_package.py && ./scripts/smoke_package.py <zip>
# ──────────────────

"""Test the actual release archive from outside the source tree."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def smoke(archive: Path) -> None:
    """Exercise the bundled CLI, including its installed runtime, in a fresh home."""
    with TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        extracted = root / "CyberOrg package"
        home = root / "test 用户"
        home.mkdir()
        if os.name == "nt":
            shutil.unpack_archive(archive, extracted)
        else:
            # PyInstaller's POSIX runtime needs its original symlinks and permissions.
            _ = subprocess.run(["unzip", "-q", archive, "-d", extracted], check=True)
        binary = extracted / ("cyber-org.exe" if os.name == "nt" else "cyber-org")
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
        _ = env.pop("CODEX_HOME", None)
        _ = env.pop("CLAUDE_CONFIG_DIR", None)
        for client in ("workbuddy", "doubao", "codex", "claude"):
            for action in ("install", "verify", "uninstall"):
                result = subprocess.run(
                    [binary, action, "--client", client, "--home", home],
                    cwd=root,
                    env=env,
                    stdout=subprocess.PIPE,
                    timeout=120,
                    check=False,
                )
                if result.returncode:
                    sys.stdout.buffer.write(result.stdout)
                    raise SystemExit(f"{action} failed for {client}")
                if action == "verify":
                    report = json.loads(result.stdout)
                    if len(report["tools"]) != 7 or report["checked_files"] != 1:
                        raise SystemExit(f"Self-test failed for {client}")
                print(f"{client}: {action} passed", flush=True)


if __name__ == "__main__":
    smoke(Path(sys.argv[1]).resolve(strict=True))
