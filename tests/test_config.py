"""Installation must preserve private client settings and remove only our registration."""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from installer.config import config_path, render

ENTRY = {
    "command": r"C:\用户 甲\python.exe",
    "args": ["-B", 'C:/用户 甲/"quoted"/server.py'],
}
UPDATE = {"command": "/opt/cyber-org", "args": []}
CLIENTS = ("workbuddy", "claude", "codex")


class ClientPaths(unittest.TestCase):
    def test_user_paths(self) -> None:
        home = Path.cwd()
        expected = {
            "codex": ".codex/config.toml",
            "claude": ".claude.json",
            "workbuddy": ".workbuddy/mcp.json",
        }
        for client, path in expected.items():
            with self.subTest(client=client):
                self.assertEqual(config_path(client, home), home / path)

    def test_explicit_home_is_independent_of_environment(self) -> None:
        home = Path.cwd()
        custom = home / "custom"
        with patch.dict(os.environ, CODEX_HOME=str(custom), CLAUDE_CONFIG_DIR=str(custom)):
            self.assertEqual(config_path("claude", home), home / ".claude.json")
            self.assertEqual(config_path("codex", home), home / ".codex/config.toml")
            self.assertEqual(config_path("claude", home, use_env=True), custom / ".claude.json")
            self.assertEqual(config_path("codex", home, use_env=True), custom / "config.toml")

    def test_unknown_client_fails(self) -> None:
        with self.assertRaises(ValueError):
            config_path("unsupported", Path.cwd())
        with self.assertRaises(ValueError):
            render("unsupported", b"", ENTRY)


class ClientRegistration(unittest.TestCase):
    def test_install_json_preserves_other_data(self) -> None:
        other = {"prefs": {"enabled": False}, "mcpServers": {"foo": {"command": "example"}}}
        for client in ("workbuddy", "claude"):
            with self.subTest(client=client):
                settings = json.loads(render(client, json.dumps(other).encode(), ENTRY))
                self.assertEqual(settings["mcpServers"].pop("cyber_org"), {"type": "stdio", **ENTRY})
                self.assertEqual(settings, other)

    def test_uninstall_preserves_later_json_edits(self) -> None:
        installed = json.loads(render("claude", b"{}", ENTRY))
        installed["projects"] = {"sample": {"history": ["x"]}}
        installed["mcpServers"]["other"] = {"type": "stdio", "command": "example"}
        result = render("claude", json.dumps(installed).encode(), None, ENTRY)
        del installed["mcpServers"]["cyber_org"]
        self.assertEqual(json.loads(result), installed)

    def test_json_invalid_or_duplicate_keys_fail_closed(self) -> None:
        for broken in (b"[", b"null", b'{"mcpServers":[]}', b'{"x":1,"x":2}', b'{"x":NaN}'):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                render("workbuddy", broken, ENTRY)

    def test_invalid_receipt_fails_before_serialization(self) -> None:
        for bad in ({"args": []}, {"command": "", "args": []}, {"command": "ok", "args": [4]}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                render("claude", b"{}", ENTRY, bad)

    def test_uninstall_cannot_remove_an_unmanaged_json_entry(self) -> None:
        for client in ("workbuddy", "claude"):
            with self.subTest(client=client), self.assertRaises(ValueError):
                render(client, b'{"mcpServers":{"cyber_org":null}}', None)

    def test_json_number_out_of_range_does_not_bypass_reinstall_checks(self) -> None:
        current = render("claude", b"{}", ENTRY).replace(b"{", b'{"ratio":NaN,', 1)
        with self.assertRaises(ValueError):
            render("claude", current, ENTRY, ENTRY)

    def test_codex_validates_the_combined_toml(self) -> None:
        for broken in (b"foo = [", b"mcp_servers = {}", b"[mcp_servers.'cyber_org']"):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                render("codex", broken, ENTRY)

    @unittest.skipUnless(sys.version_info >= (3, 11), "TOML parser in Python 3.11+")
    def test_codex_uninstall_preserves_comments_newlines_and_later_edits(self) -> None:
        import tomllib

        original = b'# user setting\r\n[mcp_servers.other]\r\ncommand="test"'
        added_after = b'\r\n[projects."sample"]\r\ntrust_level = "trusted"\r\n'
        installed = render("codex", original, ENTRY)
        parsed = tomllib.loads(installed.decode())
        self.assertEqual(parsed["mcp_servers"]["cyber_org"], ENTRY)
        result = render("codex", installed + added_after, None, ENTRY)
        self.assertEqual(result, original + added_after)

    def test_modified_server_fails_closed_on_update_and_uninstall(self) -> None:
        for client in CLIENTS:
            changed = render(client, b"", ENTRY).replace(b"server.py", b"custom.py")
            for action in (UPDATE, None):
                with self.subTest(client=client, action=action), self.assertRaises(ValueError):
                    render(client, changed, action, ENTRY)

    def test_unmanaged_server_is_not_adopted(self) -> None:
        for client in CLIENTS:
            existing = render(client, b"", ENTRY)
            with self.subTest(client=client), self.assertRaises(ValueError):
                render(client, existing, ENTRY)

    def test_managed_reinstall_is_byte_exact(self) -> None:
        for client in CLIENTS:
            installed = render(client, b"", ENTRY)
            with self.subTest(client=client):
                self.assertEqual(render(client, installed, ENTRY, ENTRY), installed)

    def test_upgrade_and_repair_have_identical_results(self) -> None:
        for client in CLIENTS:
            old = render(client, b"", ENTRY)
            with self.subTest(client=client):
                self.assertEqual(render(client, old, UPDATE, ENTRY), render(client, b"", UPDATE, ENTRY))

    def test_uninstall_when_missing_is_a_noop(self) -> None:
        for client in CLIENTS:
            with self.subTest(client=client):
                self.assertEqual(render(client, b"", None, ENTRY), b"")
