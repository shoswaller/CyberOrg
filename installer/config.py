"""Pure per-user MCP configuration updates. Ownership comes from the install receipt."""

from __future__ import annotations

import codecs
import json
import math
import os
import sys
from pathlib import Path
from typing import Final, TypeVar

if sys.version_info >= (3, 11):
    import tomllib


class ConfigError(ValueError):
    """A client file cannot safely be modified."""


_NAME: Final = "cyber_org"
_BEGIN: Final = "# >>> CyberOrg managed MCP"
_END: Final = "# <<< CyberOrg managed MCP"
_CONFLICT: Final = "已有或已修改的 cyber_org 配置，保留原配置并停止操作。"
_Entry = dict[str, object]
_Field = TypeVar("_Field")


def config_path(client: str, home: Path, use_env: bool = False) -> Path:
    """Respect client overrides only when operating on the real profile."""
    match client:  # noqa: MATCH_OK — the caller may supply any client name.
        case "codex":
            override = os.environ.get("CODEX_HOME") if use_env else None
            directory = Path(override).expanduser() if override else home / ".codex"
            filename = "config.toml"
        case "claude":
            override = os.environ.get("CLAUDE_CONFIG_DIR") if use_env else None
            directory = Path(override).expanduser() if override else home
            filename = ".claude.json"
        case "workbuddy":
            return home / ".workbuddy" / "mcp.json"
        case _:
            raise ConfigError(f"不支持的客户端 {client}")
    if not directory.is_absolute():
        raise ConfigError("客户端配置目录需要使用绝对路径。")
    return directory / filename


def _unique_fields(pairs: list[tuple[str, _Field]]) -> dict[str, _Field]:
    """Standard JSON decoding silently drops earlier duplicate keys."""
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ConfigError("JSON 配置包含重复字段，无法安全合并。")
    return result


def _finite(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ConfigError("配置文件含有无法保留的非有限数字。")
    return number


def _json(text: str, entry: _Entry | None, previous: _Entry | None) -> str:
    try:
        settings = json.loads(
            text or "{}", object_pairs_hook=_unique_fields, parse_float=_finite, parse_constant=_finite
        )
    except json.JSONDecodeError as exc:
        raise ConfigError(f"JSON 配置格式错误，第 {exc.lineno} 行。") from exc
    if not isinstance(settings, dict) or not isinstance(settings.get("mcpServers", {}), dict):
        raise ConfigError("配置文件与 mcpServers 均需为 JSON 对象。")
    servers = settings.setdefault("mcpServers", {})
    if _NAME in servers:
        if previous is None or servers[_NAME] != {"type": "stdio", **previous}:
            raise ConfigError(_CONFLICT)
        if entry == previous:
            return text
    elif entry is None:
        return text
    if entry is None:
        del servers[_NAME]
    else:
        servers[_NAME] = {"type": "stdio", **entry}
    return json.dumps(settings, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def _block(entry: _Entry, newline: str) -> str:
    """JSON string escapes and arrays of strings are valid TOML for these fields."""
    return newline.join((
        "", _BEGIN, f"[mcp_servers.{_NAME}]",
        "command = " + json.dumps(entry["command"], ensure_ascii=False),
        "args = " + json.dumps(entry["args"], ensure_ascii=False),
        _END, "",
    ))


def _toml_servers(text: str) -> _Entry:
    try:
        parsed = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError("无法安全合并 Codex TOML 配置，请检查格式与同名配置。") from exc
    servers = parsed.get("mcp_servers", {})
    if not isinstance(servers, dict):
        raise ConfigError("Codex 的 mcp_servers 必须为 TOML 表。")
    return servers


def _toml(text: str, entry: _Entry | None, previous: _Entry | None) -> str:
    newline = "\r\n" if "\r\n" in text else "\n"
    old = _block(previous, newline) if previous else None
    new = _block(entry, newline) if entry else ""
    if sys.version_info < (3, 11):
        if text and text != old:
            raise ConfigError("合并已有 Codex 配置需要 Python 3.11+ 或独立安装包。")
        return new

    servers = _toml_servers(text)
    if _NAME in servers:
        if old is None or servers[_NAME] != previous or text.count(old) != 1:
            raise ConfigError(_CONFLICT)
        before, _, after = text.partition(old)
        if not new and before and after and not before.endswith("\n") and not after.startswith(("\r", "\n")):
            new = newline
        result = before + new + after
    elif _BEGIN in text or _END in text:
        raise ConfigError(_CONFLICT)
    else:
        result = text + new
    if _toml_servers(result).get(_NAME) != entry:
        raise ConfigError(_CONFLICT)
    return result


def render(
    client: str,
    existing: bytes,
    entry: _Entry | None,
    previous: _Entry | None = None,
) -> bytes:
    """Return merged bytes. Removal and updates require a matching prior receipt."""
    for item in (entry, previous):
        if item is None:
            continue
        if (set(item) != {"command", "args"} or not isinstance(item["command"], str)
                or not item["command"] or not isinstance(item["args"], list)
                or not all(isinstance(arg, str) for arg in item["args"])):
            raise ConfigError("无效的 CyberOrg 启动配置。")
    encoding = "utf-8-sig" if existing.startswith(codecs.BOM_UTF8) else "utf-8"
    text = existing.decode(encoding)
    match client:  # noqa: MATCH_OK — reject unsupported client names explicitly.
        case "codex":
            return _toml(text, entry, previous).encode(encoding)
        case "workbuddy" | "claude":
            return _json(text, entry, previous).encode(encoding)
        case _:
            raise ConfigError(f"不支持的客户端 {client}")
