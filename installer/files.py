"""Filesystem transactions scoped to a single client and its four skill files."""

from __future__ import annotations

import hashlib
import os
import shutil
import stat
import sys
import tempfile
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import Final

SOURCE: Final = Path(__file__).resolve().parent.parent
FROZEN: Final = bool(getattr(sys, "frozen", False))
SKILLS: Final = ("dept-dev", "org-bootstrap", "org-reorg", "pmo-dispatch")
BINARY: Final = "cyber-org.exe" if os.name == "nt" else "cyber-org"


class InstallError(ValueError):
    """Installation could not proceed without risking an existing file."""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inventory(directory: Path) -> dict[str, str]:
    """Hash regular files and bundled symlinks without following directory links."""
    result: dict[str, str] = {}
    pending = [directory]
    while pending:
        path = pending.pop()
        if path == directory:
            pending.extend(directory.iterdir())
            continue
        name = path.relative_to(directory).as_posix()
        if name == "receipt.json":
            continue
        if path.is_symlink():
            if not path.resolve().is_relative_to(directory.resolve()):
                raise InstallError(f"安装目录包含外部链接，已停止操作 {path}")
            result[name] = "link:" + os.readlink(path)
        elif os.name == "nt" and getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise InstallError(f"安装目录中包含重定向路径 {path}")
        elif path.is_file():
            result[name] = digest(path.read_bytes())
        elif path.is_dir():
            pending.extend(path.iterdir())
        else:
            raise InstallError(f"无法识别目录中的文件 {path}")
    return result


def safe_path(path: Path) -> None:
    """Refuse to replace links or write through a redirected managed directory."""
    for parent in (path, *path.parents):
        if parent.is_symlink() or (os.name == "nt" and parent.exists()
                and getattr(parent.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise InstallError(f"请使用真实目录，跳过符号链接或重定向路径 {parent}")


def get_bytes(path: Path) -> bytes | None:
    safe_path(path)
    return path.read_bytes() if path.exists() else None


def replace_file(path: Path, content: bytes | None) -> None:
    """Write and fsync a sibling file before swapping it into place."""
    if content is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".cyber-org-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


@dataclass(frozen=True, slots=True)
class Edit:
    path: Path
    before: bytes | None
    after: bytes | None

    def apply(self, rollback: ExitStack) -> None:
        if get_bytes(self.path) != self.before:
            raise InstallError(f"文件刚刚被其他程序更改，已停止 {self.path}")
        if self.before != self.after:
            replace_file(self.path, self.after)
            rollback.callback(self.undo)

    def undo(self) -> None:
        if get_bytes(self.path) != self.after:
            raise InstallError(f"回滚时检测到外部修改，请检查 {self.path}")
        replace_file(self.path, self.before)


def stage_runtime(directory: Path) -> None:
    """Only distribute the core service, license and assets. Never copy a user's repo."""
    directory.parent.mkdir(mode=0o700)
    directory.mkdir()
    if FROZEN:
        binary = Path(sys.executable).resolve()
        shutil.copy2(binary, directory / BINARY)
        shutil.copytree(binary.parent / "_internal", directory / "_internal", symlinks=True)
    else:
        for name in ("server.py", "ui.html"):
            shutil.copy2(SOURCE / name, directory / name)
    shutil.copy2(SOURCE / "LICENSE", directory / "LICENSE")


def command(directory: Path) -> dict[str, object]:
    """Keep --project unset so global installs can manage multiple workspaces."""
    if FROZEN:
        return {"command": str(directory / BINARY), "args": ["serve"]}
    return {"command": sys.executable, "args": ["-I", "-B", str(directory / "server.py")]}


def exchange(current: Path, staged: Path | None, temp: Path, rollback: ExitStack) -> None:
    """Move the previous version aside until the new service passes its self-test."""
    old = temp / "old"
    if current.exists():
        current.rename(old)
        rollback.callback(old.rename, current)
    if staged is not None:
        staged.rename(current)
        rollback.callback(current.rename, staged)
