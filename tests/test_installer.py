"""Exercise the same installer commands a desktop assistant runs, in disposable homes."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CLIENTS = ("workbuddy", "codex", "claude", "doubao")


class InstallerTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="cyber-org-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "用户 甲"
        self.home.mkdir()

    def cli(self, action: str, client: str, *options: str, success: bool = True) -> dict:
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "install.py"), action, "--client", client,
             "--home", str(self.home), *options], capture_output=True, cwd=self.home,
            encoding="utf-8", timeout=45, env=dict(os.environ, PYTHONUTF8="1"),
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return json.loads(result.stdout)

    def test_four_clients_lifecycle(self) -> None:
        for client in CLIENTS:
            with self.subTest(client=client):
                installed = self.cli("install", client)
                self.assertEqual(installed["version"], "1.3.0")
                self.assertEqual(len(installed["tools"]), 7)
                self.assertEqual(installed["checked_files"], 1)
                base = self.home / ".cyber-org/clients" / client
                self.assertTrue((base / "runtime/server.py").exists())
                if client == "doubao":
                    self.assertEqual(installed["status"], "needs_setup")
                    self.assertTrue((base / "doubao/index.html").is_file())
                else:
                    self.assertTrue(Path(installed["config"]).is_file())
                    self.assertEqual(len(installed["skills"]), 4)
                if client == "workbuddy":
                    export = Path(installed["import_dir"])
                    self.assertEqual(len(list(export.glob("*.zip"))), 4)
                    self.assertEqual(list(json.loads((export / "mcp.json").read_bytes())["mcpServers"]), ["cyber_org"])
                self.assertFalse(self.cli("install", client)["changed"])
                self.assertEqual(len(self.cli("verify", client)["tools"]), 7)
                self.assertTrue(self.cli("uninstall", client)["changed"])
                self.assertFalse(base.exists())
                self.assertFalse(self.cli("uninstall", client)["changed"])

    def test_dry_run_writes_nothing_and_no_client_guess(self) -> None:
        self.cli("install", "workbuddy", "--dry-run")
        self.assertFalse(list(self.home.iterdir()))
        self.cli("verify", "codex", success=False)
        self.assertFalse(list(self.home.iterdir()))

    def test_existing_skill_conflict_and_later_changes_preserved(self) -> None:
        skill = self.home / ".agents/skills/dept-dev/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_bytes(b"my own instructions")
        self.cli("install", "codex", success=False)
        self.assertEqual(skill.read_bytes(), b"my own instructions")
        self.assertFalse((self.home / ".codex/config.toml").exists())
        skill.unlink()
        self.cli("install", "codex")
        skill.write_bytes(b"my changes")
        self.cli("upgrade", "codex", success=False)
        self.cli("uninstall", "codex", success=False)
        self.assertEqual(skill.read_bytes(), b"my changes")

    def test_repair_and_original_settings(self) -> None:
        config = self.home / ".workbuddy/mcp.json"
        config.parent.mkdir()
        original = b'{ "other": "keep this" }\n'
        config.write_bytes(original)
        self.cli("install", "workbuddy")
        self.assertEqual(json.loads(config.read_bytes())["other"], "keep this")
        skill = self.home / ".workbuddy/skills/org-bootstrap/SKILL.md"
        skill.unlink()
        self.cli("verify", "workbuddy", success=False)
        self.cli("repair", "workbuddy")
        self.assertTrue(skill.exists())
        self.cli("uninstall", "workbuddy")
        self.assertEqual(config.read_bytes(), original)

    def test_postinstall_failure_rolls_back(self) -> None:
        import install
        original = self.home / ".claude.json"
        original.write_bytes(b'{"unchanged":true}')
        with patch("installer.lifecycle.probe", side_effect=ValueError("probe failed")), redirect_stdout(io.StringIO()):
            self.assertNotEqual(install.main(["install", "--client", "claude", "--home", str(self.home)]), 0)
        self.assertEqual(original.read_bytes(), b'{"unchanged":true}')
        self.assertFalse((self.home / ".cyber-org/clients/claude").exists())
        self.assertFalse(list(self.home.rglob("SKILL.md")))

    def test_unrelated_edits_and_managed_files(self) -> None:
        config = self.home / ".claude.json"
        self.cli("install", "claude")
        updated = json.loads(config.read_bytes())
        updated["after"] = "user changed this"
        config.write_text(json.dumps(updated), encoding="utf-8")
        self.cli("uninstall", "claude")
        self.assertEqual(json.loads(config.read_bytes())["after"], "user changed this")
        self.assertNotIn("cyber_org", json.loads(config.read_bytes()).get("mcpServers", {}))

    def test_corrupt_receipt_stops_with_readable_error(self) -> None:
        result = self.cli("install", "workbuddy")
        receipt = Path(result["root"]) / "receipt.json"
        data = json.loads(receipt.read_bytes())
        del data["version"]
        receipt.write_text(json.dumps(data), encoding="utf-8")
        self.cli("verify", "workbuddy", success=False)
        self.cli("uninstall", "workbuddy", success=False)
        self.assertTrue(receipt.is_file())

    def test_external_write_while_staging_is_never_discarded(self) -> None:
        from installer import lifecycle
        location = lifecycle.Profile.locate("workbuddy", self.home)
        lifecycle.run(location, "install")
        user_file = location.root / "user.txt"
        prepare = lifecycle.prepare

        def concurrently(*args) -> None:
            prepare(*args)
            user_file.write_bytes(b"keep")

        with patch("installer.lifecycle.prepare", concurrently), self.assertRaises(ValueError):
            lifecycle.run(location, "upgrade")
        self.assertEqual(user_file.read_bytes(), b"keep")

    def test_detect_single_or_multiple_clients(self) -> None:
        (self.home / ".workbuddy").mkdir()
        self.assertEqual(self.cli("install", "auto", "--dry-run")["client"], "workbuddy")
        (self.home / ".codex").mkdir()
        self.cli("install", "auto", "--dry-run", success=False)

    def test_codex_custom_home_contains_both_config_and_skills(self) -> None:
        from installer.lifecycle import Profile
        custom = self.home / "test codex"
        with patch.dict(os.environ, CODEX_HOME=str(custom)):
            profile = Profile.locate("codex", None)
            self.assertEqual(profile.config, custom / "config.toml")
            self.assertEqual(profile.skills, custom / "skills")
            self.assertEqual(Profile.locate("codex", self.home).skills, self.home / ".agents/skills")

    def test_upgrade_preserves_user_data_and_restores_missing_runtime(self) -> None:
        result = self.cli("install", "workbuddy")
        ledger = self.home / "PROJECT_MODULES.json"
        ledger.write_bytes(b"keep project")
        script = Path(result["root"]) / "runtime/server.py"
        script.unlink()
        self.assertTrue(self.cli("upgrade", "workbuddy")["changed"])
        self.assertEqual(script.read_bytes(), (ROOT / "server.py").read_bytes())
        self.cli("uninstall", "workbuddy")
        self.assertEqual(ledger.read_bytes(), b"keep project")
