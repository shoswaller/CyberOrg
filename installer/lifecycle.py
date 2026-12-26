"""Plan and commit reversible per-user installs. No network access is needed here."""

from __future__ import annotations

import json
import os
import re
import tempfile
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

from server import SERVER_VERSION

from .config import config_path, render
from .doubao import artifacts, connector_fields, skill_exports
from .files import (
    SKILLS, SOURCE, Edit, InstallError, command, digest, exchange, get_bytes, inventory,
    replace_file, safe_path, stage_runtime,
)
from .probe import probe


@dataclass(frozen=True, slots=True)
class Profile:
    client: str
    root: Path
    config: Path | None
    skills: Path | None

    @classmethod
    def locate(cls, client: str, home: Path | None) -> Profile:
        user = (home or Path.home()).expanduser().resolve()
        root = user / ".cyber-org/clients" / client
        if client == "doubao":
            return cls(client, root, None, None)
        config = config_path(client, user, use_env=home is None)
        skills = user / {"codex": ".agents", "workbuddy": ".workbuddy", "claude": ".claude"}[client]
        override = {"claude": "CLAUDE_CONFIG_DIR", "codex": "CODEX_HOME"}.get(client)
        if home is None and override and os.getenv(override):
            skills = config.parent
        return cls(client, root, config, skills / "skills")

    def paths(self) -> dict[str, object]:
        return {"client": self.client, "root": str(self.root),
                "config": str(self.config) if self.config else None,
                "skills": [str(self.skills / name) for name in SKILLS] if self.skills else []}


def read_receipt(profile: Profile, strict: bool) -> tuple[dict, dict[str, str], bytes | None]:
    """Check file ownership before either removal or replacement."""
    root = profile.root
    safe_path(root)
    if not root.exists():
        return {}, {}, None
    raw = get_bytes(root / "receipt.json")
    if not raw:
        raise InstallError(f"找不到安装记录，保留原目录 {root}")
    data = json.loads(raw)
    if (not isinstance(data, dict) or data.get("profile") != profile.paths()
            or not isinstance(data.get("version"), str) or not data["version"]
            or not isinstance(data.get("files"), dict) or not data["files"]
            or not isinstance(data.get("entry"), dict) or set(data["entry"]) != {"command", "args"}
            or not isinstance(data["entry"]["command"], str)
            or not isinstance(data["entry"]["args"], list)
            or not all(isinstance(arg, str) for arg in data["entry"]["args"])
            or not isinstance(data.get("skills"), dict)
            or set(data["skills"]) != (set(SKILLS) if profile.skills else set())
            or not all(isinstance(v, str) and re.fullmatch(r"[a-f0-9]{64}|link:.+", v)
                       for v in [*data["files"].values(), *data["skills"].values()])):
        raise InstallError("安装记录或配置路径已变化，请使用原客户端目录。")
    files = inventory(root)
    if any(data["files"].get(k) != v for k, v in files.items()):
        raise InstallError(f"安装目录中有新增或改动的文件，请先移出或备份 {root}")
    if strict and files != data["files"]:
        raise InstallError("安装文件缺失，请执行 repair。")
    return data, files, raw


def settings(profile: Profile, prior: dict, entry: dict | None, record: dict) -> Edit | None:
    """Preserve original bytes on removal when the client made no subsequent edits."""
    if not profile.config:
        return None
    before = get_bytes(profile.config)
    after = render(profile.client, before or b"", entry, prior.get("entry"))
    if before is None and not entry:
        return None
    if prior and prior.get("updated") == digest(before or b""):
        backup = get_bytes(profile.root / "original.config")
        if prior.get("original") != (digest(backup) if backup is not None else None):
            raise InstallError("原始配置备份已丢失或改变，请先核对安装记录。")
        if not entry:
            return Edit(profile.config, before, backup)
    else:
        backup = before
        # Never roll back subsequent user preferences to an older snapshot.
        if prior:
            backup = render(profile.client, before or b"", None, prior["entry"]) if before else None
    record["original"] = digest(backup) if backup is not None else None
    record["updated"] = digest(after)
    return Edit(profile.config, before, after)


def skill_edits(profile: Profile, prior: dict, record: dict, remove: bool) -> list[Edit]:
    if not profile.skills:
        return []
    edits = []
    for name in SKILLS:
        path = profile.skills / name / "SKILL.md"
        before = get_bytes(path)
        if before is not None and prior.get("skills", {}).get(name) != digest(before):
            raise InstallError(f"保留同名或用户修改过的技能，请先核对 {path}")
        if not prior and path.parent.exists() and any(path.parent.iterdir()):
            raise InstallError(f"已有同名技能目录，请先核对 {path.parent}")
        after = None if remove else (SOURCE / "skills" / name / "SKILL.md").read_bytes()
        if after is not None:
            record["skills"][name] = digest(after)
        edits.append(Edit(path, before, after))
    return edits


def prepare(stage: Path, profile: Profile, prior: dict, record: dict, edit: Edit | None) -> None:
    stage_runtime(stage / "runtime")
    if edit and record["original"] is not None:
        if prior and prior.get("updated") == digest(edit.before or b""):
            raw = get_bytes(profile.root / "original.config")
        elif prior:
            raw = render(profile.client, edit.before or b"", None, prior["entry"])
        else:
            raw = edit.before
        if raw is None or digest(raw) != record["original"]:
            raise InstallError("无法保留现有配置备份。")
        replace_file(stage / "original.config", raw)
    if profile.client == "doubao":
        for name, payload in artifacts(record["entry"], SOURCE / "skills").items():
            replace_file(stage / "doubao" / name, payload)
    if profile.client == "workbuddy":
        registration = render("workbuddy", b"", record["entry"])
        replace_file(stage / "import/mcp.json", registration)
        for name, payload in skill_exports(SOURCE / "skills").items():
            if name.endswith(".zip"):
                replace_file(stage / "import" / name, payload)
    record["files"] = inventory(stage)
    replace_file(stage / "receipt.json", (json.dumps(record, indent=2) + "\n").encode())


def report(profile: Profile, entry: dict, changed: bool) -> dict:
    result = probe(entry)
    if result["version"] != SERVER_VERSION:
        raise InstallError("服务版本和安装器不一致，请使用同一发行版本。")
    result.update(profile.paths(), status="configured", changed=changed)
    if profile.client == "workbuddy":
        result.update(import_dir=str(profile.root / "import"))
    if profile.client == "doubao":
        result.update(status="needs_setup", connector=connector_fields(entry),
                      prepared_skills=list(SKILLS),
                      guide=str(profile.root / "doubao/index.html"))
    return result


def transact(profile: Profile, action: str, preview: bool) -> dict:
    """All writes stay reversible until the installed service passes its MCP check."""
    remove, verify = action == "uninstall", action == "verify"
    prior, snapshot, receipt = read_receipt(profile, strict=verify)
    root = profile.root
    if not prior and remove:
        return {**profile.paths(), "status": "absent", "changed": False}
    if not prior and (verify or action == "repair"):
        raise InstallError("未找到安装记录，请先安装。")
    entry = command(root / "runtime")
    record = {"version": SERVER_VERSION, "entry": entry, "profile": profile.paths(), "skills": {}}
    config = settings(profile, prior, None if remove else entry, record)
    skills = skill_edits(profile, prior, record, remove)
    edits = [*skills, *([config] if config else [])]
    dirty = any(edit.before != edit.after for edit in edits)
    if preview:
        return {**profile.paths(), "status": "preview", "action": action, "changed": False}
    if verify:
        if dirty or prior["entry"] != entry or prior["version"] != SERVER_VERSION:
            raise InstallError("配置、技能或启动方式不匹配，请使用原安装方式执行 repair。")
        return report(profile, entry, False)
    with tempfile.TemporaryDirectory(dir=root.parent, prefix=".stage-") as folder, ExitStack() as rollback:
        temp = Path(folder)
        stage = temp / "new"
        if not remove:
            prepare(stage, profile, prior, record, config)
        if (root.exists() != bool(prior) or get_bytes(root / "receipt.json") != receipt
                or (prior and inventory(root) != snapshot)):
            raise InstallError("安装过程中目录已变化，已停止，请核对文件后重试。")
        changed = remove or record != prior or snapshot != prior.get("files")
        if changed:
            exchange(root, None if remove else stage, temp, rollback)
        for edit in edits:
            edit.apply(rollback)
        if remove:
            result = {**profile.paths(), "status": "removed", "changed": True}
        else:
            result = report(profile, entry, changed or dirty)
        rollback.pop_all()
    if remove:
        for edit in skills:
            if edit.path.parent.is_dir() and not any(edit.path.parent.iterdir()):
                edit.path.parent.rmdir()
    return result


def run(profile: Profile, action: str, preview: bool = False) -> dict:
    if preview or action == "verify" or (action == "uninstall" and not profile.root.exists()):
        return transact(profile, action, preview)
    safe_path(profile.root)
    profile.root.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = profile.root.with_suffix(".lock")
    try:
        lock.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise InstallError(f"另一个安装任务可能正在运行，请检查 {lock}") from exc
    try:
        return transact(profile, action, False)
    finally:
        lock.rmdir()
