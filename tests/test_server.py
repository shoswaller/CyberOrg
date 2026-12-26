"""End-to-end tests for CyberOrg MCP stdio server and --web HTTP board."""

from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
SERVER_PY = REPO_ROOT / "server.py"


def run_mcp_session(requests: list[dict], env_extra: dict[str, str]) -> list[dict]:
    env = dict(os.environ, **env_extra)
    proc = subprocess.Popen(
        [sys.executable, str(SERVER_PY)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env=env,
    )
    payload = "\n".join(json.dumps(r) for r in requests) + "\n"
    out, err = proc.communicate(payload, timeout=15)
    if proc.returncode != 0:
        raise AssertionError(f"Server exited {proc.returncode}: {err}")
    return [json.loads(line) for line in out.splitlines() if line.strip()]


class CyberOrgTests(unittest.TestCase):
    def test_empty_registry_and_full_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            data_dir = tmp_path / "data"
            proj_a = tmp_path / "ProjA"
            (proj_a / "src" / "core").mkdir(parents=True)
            (proj_a / "src" / "core" / "db.py").write_text("# db", encoding="utf-8")
            (proj_a / "src" / "app.py").write_text("# app", encoding="utf-8")
            (proj_a / "README.md").write_text("# ProjA", encoding="utf-8")

            env_extra = {"CYBER_ORG_DATA_DIR": str(data_dir)}

            # 1. Empty registry open_org_board returns clean empty onboarding state
            res = run_mcp_session(
                [
                    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
                    {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                    {"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": "ui://cyber-org/board.html"}},
                    {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "open_org_board", "arguments": {}}},
                    {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "scan_project_skeleton", "arguments": {"projectPath": str(proj_a)}}},
                ],
                env_extra,
            )
            by_id = {m["id"]: m["result"] for m in res}
            self.assertEqual(by_id[1]["serverInfo"]["name"], "CyberOrg")
            self.assertEqual(by_id[4]["structuredContent"]["projectName"], "CyberOrg")
            self.assertEqual(len(by_id[2]["tools"]), 12)
            self.assertEqual(by_id[3]["contents"][0]["mimeType"], "text/html;profile=mcp-app")
            self.assertFalse(by_id[4]["structuredContent"]["initialized"])
            self.assertTrue(by_id[4]["structuredContent"]["emptyRegistry"])
            self.assertFalse(by_id[5]["structuredContent"]["isEmpty"])
            self.assertIn("README.md", by_id[5]["structuredContent"]["manifests"])

            # 2. Initialize ledger, update status, append log, check boundaries
            res2 = run_mcp_session(
                [
                    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
                    {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {
                            "name": "init_org_ledger",
                            "arguments": {
                                "projectPath": str(proj_a),
                                "projectName": "ProjA",
                                "scanRoots": ["src"],
                                "layers": [
                                    {"id": "platform", "name": "Platform"},
                                    {"id": "business", "name": "Business"},
                                ],
                                "departments": [
                                    {"id": "core", "name": "Core", "layer": "platform", "summary": "DB", "files": ["src/core/**"]},
                                    {"id": "app", "name": "App", "layer": "business", "summary": "Main", "files": ["src/app.py"]},
                                ],
                            },
                        },
                    },
                    {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "set_dept_status", "arguments": {"deptId": "app", "status": "working", "owner": "dev-1"}}},
                    {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "append_dept_log", "arguments": {"deptId": "app", "title": "test", "changes": "added route"}}},
                    {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "check_boundaries", "arguments": {"projectPath": str(proj_a)}}},
                ],
                env_extra,
            )
            by_id2 = {m["id"]: m["result"] for m in res2}
            self.assertTrue(by_id2[2]["structuredContent"]["boundaryHealth"]["ok"])
            self.assertTrue((proj_a / "AGENTS.md").exists())
            self.assertTrue((proj_a / ".agents/rules/project-architecture.md").exists())
            self.assertEqual(by_id2[3]["structuredContent"]["department"]["status"], "working")
            self.assertIn("added route", (proj_a / "docs/logs/app.md").read_text(encoding="utf-8"))
            self.assertTrue(by_id2[5]["structuredContent"]["ok"])

            # 3. Detect unmapped new file & conflict
            (proj_a / "src" / "orphan.py").write_text("# unowned", encoding="utf-8")
            res3 = run_mcp_session(
                [
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "check_boundaries", "arguments": {"projectPath": str(proj_a)}}},
                    {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "app_poll_board", "arguments": {"lastStamp": ""}}},
                ],
                env_extra,
            )
            b_check = res3[0]["result"]["structuredContent"]
            self.assertFalse(b_check["ok"])
            self.assertIn("src/orphan.py", b_check["unmapped"])
            poll1 = res3[1]["result"]["structuredContent"]
            self.assertTrue(poll1["changed"])

            # 4. Second poll with same stamp returns changed=False
            res4 = run_mcp_session(
                [
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "app_poll_board", "arguments": {"lastStamp": poll1["stamp"]}}},
                ],
                env_extra,
            )
            self.assertFalse(res4[0]["result"]["structuredContent"]["changed"])

    def test_board_starts_without_dns(self) -> None:
        import http.server

        from server import BoardServer

        with patch("socket.getfqdn", side_effect=AssertionError("unexpected DNS request")):
            with BoardServer(("127.0.0.1", 0), http.server.BaseHTTPRequestHandler) as board:
                self.assertEqual(board.server_name, "127.0.0.1")
                self.assertGreater(board.server_port, 0)

    def test_web_mode_http_api(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            env = dict(os.environ, CYBER_ORG_DATA_DIR=str(data_dir))
            proc = subprocess.Popen(
                [sys.executable, str(SERVER_PY), "--web", "--host", "127.0.0.1", "--port", "0"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                env=env,
            )
            try:
                ready: queue.Queue[str] = queue.Queue()
                assert proc.stdout is not None
                stream = proc.stdout
                threading.Thread(target=lambda: ready.put(stream.readline()), daemon=True).start()
                line = ready.get(timeout=30).strip()
                if not line:
                    self.fail(f"Web server exited before startup: {proc.communicate(timeout=5)[1]}")
                url = line.split()[-1]
                self.assertRegex(url, r"^http://127\.0\.0\.1:[1-9][0-9]*$")
                local = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with local.open(url + "/healthz", timeout=10) as resp:
                    self.assertTrue(json.load(resp)["ok"])
                with local.open(url + "/", timeout=10) as resp:
                    html = resp.read().decode("utf-8")
                    self.assertIn("CyberOrg", html)

                req = urllib.request.Request(
                    url + "/api/tool",
                    data=json.dumps({"name": "app_get_board_state", "arguments": {}}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with local.open(req, timeout=10) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(body["structuredContent"]["emptyRegistry"])
            finally:
                proc.terminate()
                proc.communicate(timeout=5)


if __name__ == "__main__":
    unittest.main()
