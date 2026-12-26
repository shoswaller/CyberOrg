"""Local end-to-end installation check for CyberOrg's STDIO service."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Final

TOOLS: Final = (
    "scan_project_skeleton", "init_org_ledger", "open_org_board",
    "set_dept_status", "append_dept_log", "check_boundaries", "reorg_dept",
)
BOARD: Final = "ui://cyber-org/board.html"
PROTOCOL: Final = "2025-06-18"


class ProbeError(ValueError):
    """Verification error safe to display without dumping client settings or stdout."""


def _requests(project: Path) -> bytes:
    """Build one line per JSON-RPC message, including the initialized notification."""
    path = {"projectPath": str(project)}
    calls = (
        ("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
                        "clientInfo": {"name": "CyberOrg-installer", "version": "1"}}),
        ("notifications/initialized", {}),
        ("tools/list", {}),
        ("resources/read", {"uri": BOARD}),
        ("tools/call", {"name": "init_org_ledger", "arguments": {
            **path, "scanRoots": ["src"], "targetAgents": ["generic"],
            "departments": [{"id": "demo", "name": "Demo", "layer": "business",
                             "summary": "Install check", "files": ["src/sample.txt"]}],
        }}),
        ("tools/call", {"name": "open_org_board", "arguments": path}),
        ("tools/call", {"name": "check_boundaries", "arguments": path}),
    )
    lines = []
    for number, (method, params) in enumerate(calls):
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        if method != "notifications/initialized":
            message["id"] = number
        lines.append(json.dumps(message))
    return ("\n".join(lines) + "\n").encode("utf-8")


def _check_responses(stdout: bytes) -> tuple[str, int]:
    """Check the service identity, the tool catalog, the embedded app and the demo."""
    try:
        replies = {}
        for line in stdout.splitlines():
            packet = json.loads(line)
            number = packet["id"]
            result = packet["result"]
            if (type(number) is not int or number in replies or "error" in packet
                    or packet["jsonrpc"] != "2.0" or result.get("isError")):
                raise ProbeError("CyberOrg MCP 返回错误，请检查服务版本与安装文件。")
            replies[number] = result
        greeting = replies[0]
        server = greeting["serverInfo"]
        version = server["version"]
        if (greeting["protocolVersion"] != PROTOCOL or server["name"] != "CyberOrg"
                or not isinstance(version, str) or not version):
            raise ProbeError("CyberOrg MCP 握手失败。")
        names = {tool["name"] for tool in replies[2]["tools"]}
        if not names.issuperset(TOOLS):
            raise ProbeError("CyberOrg MCP 工具不完整。")
        board = replies[3]["contents"][0]
        if board["uri"] != BOARD or "<html" not in board["text"].lower():
            raise ProbeError("CyberOrg 看板资源异常。")
        health = replies[6]["structuredContent"]
        if (replies[4]["structuredContent"]["boundaryHealth"]["ok"] is not True
                or replies[5]["structuredContent"]["initialized"] is not True
                or health["ok"] is not True or health["departmentCount"] != 1
                or health["scannedCount"] != 1 or health["missingPaths"] != []):
            raise ProbeError("CyberOrg 测试项目未通过边界检查。")
    except (KeyError, TypeError, IndexError, AttributeError, json.JSONDecodeError, UnicodeError) as exc:
        raise ProbeError("CyberOrg MCP 响应不完整或格式错误。") from exc
    return version, health["scannedCount"]


def probe(entry: dict[str, object]) -> dict[str, object]:  # noqa: OBJECT_OK — shared installer API
    """Verify an installer-generated command without opening any registered workspaces."""
    command, args = entry.get("command"), entry.get("args")
    if not (isinstance(command, str) and command and isinstance(args, list)
            and all(isinstance(arg, str) for arg in args)):
        raise ProbeError("CyberOrg MCP 启动配置无效。")
    with tempfile.TemporaryDirectory(prefix="cyberorg-check-") as directory:
        root = Path(directory).resolve()
        project = root / "project"
        (project / "src").mkdir(parents=True)
        (project / "src/sample.txt").write_bytes(b"sample")
        env = dict(os.environ, CYBER_ORG_REGISTRY=str(root / "registry.json"),
                   CYBER_ORG_PROJECT=str(project), CYBER_ORG_DATA_DIR=str(root),
                   PYINSTALLER_RESET_ENVIRONMENT="1")
        try:
            result = subprocess.run(
                [command, *args], input=_requests(project), stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, cwd=root, env=env, timeout=20, check=True,
            )
        except subprocess.TimeoutExpired as exc:
            raise ProbeError("CyberOrg MCP 自检超时。") from exc
        except (OSError, subprocess.CalledProcessError, ValueError) as exc:
            raise ProbeError("CyberOrg MCP 服务无法正常启动或退出。") from exc
        version, count = _check_responses(result.stdout)
        return {"version": version, "tools": list(TOOLS), "checked_files": count}
