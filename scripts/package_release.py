#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyinstaller==6.22.3"]
# ///

# ─── How to run ───
# 1. Install uv (if not installed):
#      curl -LsSf https://astral.sh/uv/install.sh | sh
# 2. Run directly (no venv, no pip install needed):
#      uv run --python 3.13 scripts/package_release.py
# 3. Or make executable and run:
#      chmod +x scripts/package_release.py && ./scripts/package_release.py
# ──────────────────

"""Build a native, relocatable CyberOrg ZIP and exercise it before delivery."""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[1]


def archive_name() -> str:
    """Reject a version mismatch before generating any release assets."""
    with (ROOT / "pyproject.toml").open("rb") as manifest:
        version = str(tomllib.load(manifest)["project"]["version"])
    if json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))["version"] != version:
        raise SystemExit("plugin.json and pyproject.toml versions must agree")
    if os.getenv("GITHUB_REF_TYPE") == "tag" and os.getenv("GITHUB_REF_NAME") != f"v{version}":
        raise SystemExit(f"Expected tag v{version}")
    target = {"darwin": "macos", "linux": "linux", "win32": "windows"}[sys.platform]
    arch = {"x86_64": "x64", "amd64": "x64", "aarch64": "arm64", "arm64": "arm64"}
    return f"CyberOrg-v{version}-{target}-{arch[platform.machine().lower()]}.zip"


def build(directory: Path) -> Path:
    """Keep PyInstaller intermediates outside the repository and out of the ZIP."""
    archive = directory / archive_name()
    _ = subprocess.run(
        [
            sys.executable, "-m", "PyInstaller",
            "--onedir", "--noupx", "--name", "cyber-org",
            "--distpath", directory / "out",
            "--specpath", directory,
            "--workpath", directory / "work",
            "--add-data", f"{ROOT / 'ui.html'}:.",
            "--add-data", f"{ROOT / 'LICENSE'}:.",
            "--add-data", f"{ROOT / 'skills'}:skills",
            ROOT / "install.py",
        ],
        check=True,
        cwd=ROOT,
    )
    bundle = directory / "out" / "cyber-org"
    _ = shutil.copyfile(ROOT / "LICENSE", bundle / "LICENSE")
    if os.name == "nt":
        _ = shutil.make_archive(str(archive.with_suffix("")), "zip", bundle)
    else:
        _ = subprocess.run(["zip", "-qry", archive, "."], cwd=bundle, check=True)
    return archive


def main() -> None:
    """Only export archives that succeeded after extraction to a different path."""
    output = Path.cwd() / "dist"
    with TemporaryDirectory() as folder:
        archive = build(Path(folder))
        _ = subprocess.run([sys.executable, ROOT / "scripts/smoke_package.py", archive], check=True)
        output.mkdir(exist_ok=True)
        _ = shutil.copyfile(archive, output / archive.name)


if __name__ == "__main__":
    main()
