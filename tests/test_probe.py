"""Exercise the installer's STDIO check against real and damaged installs."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from installer.probe import probe

ROOT = Path(__file__).resolve().parents[1]


class ProbeTests(unittest.TestCase):
    def test_installed_service_uses_an_isolated_project(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "业务资料"
            project.mkdir()
            registry = Path(directory) / "registry.json"
            registry.write_bytes(b"{}")
            args = ["-B", str(ROOT / "server.py"), "--project", str(project)]
            with patch.dict(os.environ, CYBER_ORG_REGISTRY=str(registry)):
                result = probe({"command": sys.executable, "args": args})

            self.assertEqual(result["version"], json.loads((ROOT / "plugin.json").read_bytes())["version"])
            self.assertEqual(result["checked_files"], 1)
            self.assertCountEqual(result["tools"], [
                "scan_project_skeleton", "init_org_ledger", "open_org_board",
                "set_dept_status", "append_dept_log", "check_boundaries", "reorg_dept",
            ])
            self.assertEqual(registry.read_bytes(), b"{}")
            self.assertEqual(list(project.iterdir()), [])

    def test_missing_board_fails_verification(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            script = shutil.copyfile(ROOT / "server.py", Path(directory) / "server.py")
            with self.assertRaises(ValueError):
                probe({"command": sys.executable, "args": ["-B", str(script)]})

    def test_incomplete_tool_catalog_fails_even_if_board_is_healthy(self) -> None:
        command = (
            "import sys; sys.path.insert(0, sys.argv[1]); import server; "
            "server.TOOLS[:] = [t for t in server.TOOLS if t['name'] != 'append_dept_log']; "
            "server.main([])"
        )
        with self.assertRaises(ValueError):
            probe({"command": sys.executable, "args": ["-B", "-c", command, str(ROOT)]})

    def test_invalid_process_output_does_not_leak_into_errors(self) -> None:
        for program in ("print('PRIVATE')", "print('{}')", "raise SystemExit('PRIVATE')", "pass"):
            with self.subTest(program=program):
                with self.assertRaises(ValueError) as error:
                    probe({"command": sys.executable, "args": ["-c", program]})
                self.assertNotIn("PRIVATE", str(error.exception))

    def test_missing_command_cannot_pass(self) -> None:
        for entry in ({"command": "cyberorg-missing-command-82db", "args": []},
                      {"command": sys.executable, "args": "-V"}, {}):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                probe(entry)
