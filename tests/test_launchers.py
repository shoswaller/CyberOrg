"""Exercise the native launchers offline without touching a client installation."""

from __future__ import annotations

import hashlib
import os
import platform
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    ("Windows", "AMD64"): "windows-x64",
    ("Linux", "x86_64"): "linux-x64",
    ("Darwin", "arm64"): "macos-arm64",
    ("Darwin", "x86_64"): "macos-x64",
}
TARGET = TARGETS.get((platform.system(), platform.machine()))


@unittest.skipUnless(TARGET, "No standalone archive for this platform")
class LauncherTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory(prefix="CyberOrg test ")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.scratch = self.root / "temporary folders"
        self.scratch.mkdir()
        archive = self.root / f"CyberOrg-v1.3.0-{TARGET}.zip"
        with zipfile.ZipFile(archive, "w") as package:
            if os.name == "nt":
                # findstr receives "install" as the search term, all other arguments as file names.
                tool = Path(os.environ["SystemRoot"]) / "System32" / "findstr.exe"
                package.write(tool, "cyber-org.exe")
                script = shutil.copy(ROOT / "install.ps1", self.root)
                self.command = ["powershell.exe", "-NoProfile", "-File", str(script)]
            else:
                if not shutil.which("unzip"):
                    self.skipTest("unzip is required for the Unix release launcher")
                package.writestr("cyber-org", '#!/bin/sh\nprintf "%s\\n" "$@"\n')
                self.command = ["sh", str(ROOT / "install.sh")]
        self.digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        self.name = archive.name
        self.cli_args = ["--client", "doubao", "--home", "path with spaces & punctuation"]
        for arg in self.cli_args:
            (self.root / arg).write_text("install " + arg + "\n", encoding="ascii")

    def launch(self, digest: str) -> subprocess.CompletedProcess[bytes]:
        (self.root / "SHA256SUMS").write_text(
            f"{'a' * 64}  another.zip\n{digest}  {self.name}\n", encoding="ascii"
        )
        result = subprocess.run(
            [*self.command, "--offline-dir", str(self.root), "install", *self.cli_args],
            cwd=self.root,
            env={**os.environ, **dict.fromkeys(("TEMP", "TMP", "TMPDIR"), str(self.scratch))},
            capture_output=True,
            timeout=30,
            check=False,
        )
        self.assertFalse(list(self.scratch.glob("CyberOrg*")))
        return result

    def test_verified_download_preserves_arguments(self) -> None:
        result = self.launch(self.digest)
        self.assertEqual(result.returncode, 0, result.stderr)
        for arg in self.cli_args:
            self.assertIn(arg.encode("ascii"), result.stdout)

    def test_mismatched_archive_is_not_executed(self) -> None:
        result = self.launch("0" * 64)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"SHA256", result.stderr)
        self.assertNotIn(b"doubao", result.stdout)
