#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
# How to run: python -B install.py install --client codex
"""CyberOrg per-user installer. Only 'serve' writes MCP messages to stdout."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import server
from installer.files import InstallError
from installer.lifecycle import Profile, run

CLIENTS = ("codex", "claude", "workbuddy", "doubao")


def detect(home: Path | None) -> str:
    """Prefer an explicit host signal. Do not guess among multiple clients."""
    if home is None:
        active = {name for var, name in (("CODEX_THREAD_ID", "codex"), ("CLAUDECODE", "claude"))
                  if os.environ.get(var)}
        if len(active) == 1:
            return active.pop()
    user = home or Path.home()
    found = [c for c in CLIENTS if (user / f".{c}").is_dir() or (user / ".cyber-org/clients" / c).is_dir()]
    if len(found) == 1:
        return found[0]
    raise InstallError("无法确定当前客户端，请指定 --client codex、claude、workbuddy 或 doubao。")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["serve"]:
        server.main(args[1:])
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "verify", "repair", "upgrade", "uninstall"))
    parser.add_argument("--client", choices=(*CLIENTS, "auto"), default="auto")
    parser.add_argument("--home", type=Path, help="Isolated user root for testing. Ignores client environment overrides.")
    parser.add_argument("--dry-run", action="store_true", help="Check paths and conflicts without writing files.")
    parser.add_argument("--version", action="version", version=server.SERVER_VERSION)
    options = parser.parse_args(args)
    try:
        client = detect(options.home) if options.client == "auto" else options.client
        result = run(Profile.locate(client, options.home), options.action, options.dry_run)
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
