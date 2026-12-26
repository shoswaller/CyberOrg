"""Validate the offline Doubao Work handoff without touching a user's client."""

from __future__ import annotations

import json
import os
import shlex
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from installer import doubao

SKILLS = Path(__file__).resolve().parents[1] / "skills"
ENTRY: dict[str, object] = {
    "command": "C:/Program Files/Python/python.exe",
    "args": ["-B", "C:/我的工作 目录/CyberOrg/server.py", "--data-dir", "C:/我的工作 目录/登记"],
}


class DoubaoTests(unittest.TestCase):
    def test_paths_and_args_with_spaces(self) -> None:
        fields = doubao.connector_fields(ENTRY)

        self.assertEqual(fields["command"], ENTRY["command"])
        self.assertEqual(fields["transport"], "STDIO")
        self.assertEqual(fields["name"], "cyber_org")
        self.assertEqual(fields["env"], "")
        self.assertEqual(shlex.split(fields["args"]), ENTRY["args"])

    def test_json_preserves_raw_argv(self) -> None:
        files = doubao.artifacts(ENTRY, SKILLS)

        self.assertEqual(json.loads(files["connector.json"])["mcpServers"]["cyber_org"], ENTRY)

    def test_copy_page_escapes_html_in_paths(self) -> None:
        entry: dict[str, object] = {"command": "/A & B/服务", "args": ["</textarea><script>alert(0)</script>"]}

        page = doubao.artifacts(entry, SKILLS)["index.html"].decode()

        self.assertIn("/A &amp; B/服务", page)
        self.assertNotIn("</textarea><script>alert(0)</script>", page)
        self.assertIn("&lt;/textarea&gt;", page)

    def test_skills_are_individual_zips_and_uploadable_folders(self) -> None:
        files = doubao.artifacts(ENTRY, SKILLS)

        for name in ("org-bootstrap", "dept-dev", "pmo-dispatch", "org-reorg"):
            with self.subTest(name=name), ZipFile(BytesIO(files[f"{name}.zip"])) as archive:
                expected = (SKILLS / name / "SKILL.md").read_bytes()
                self.assertEqual(archive.read("SKILL.md"), expected)
                self.assertEqual(files[f"skills/{name}/SKILL.md"], expected)

    def test_repeatable_archives_have_fixed_timestamp(self) -> None:
        files = doubao.artifacts(ENTRY, SKILLS)

        with ZipFile(BytesIO(files["org-bootstrap.zip"])) as archive:
            self.assertEqual(archive.getinfo("SKILL.md").date_time, (1980, 1, 1, 0, 0, 0))

    def test_missing_skill_fails_before_handoff(self) -> None:
        with TemporaryDirectory() as temp, self.assertRaises(FileNotFoundError):
            doubao.artifacts(ENTRY, Path(temp))

    def test_reject_multiline_or_invalid_connector_fields(self) -> None:
        for entry in (
            {"command": "python", "args": "-B"},
            {"command": "", "args": []},
            {"command": "a" + os.linesep + "b", "args": []},
            {"command": "python", "args": ["-B", None]},
            {"command": "python", "args": ["-B\nmalformed"]},
        ):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                doubao.connector_fields(entry)
