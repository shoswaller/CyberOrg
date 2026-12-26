#!/usr/bin/env python3
"""CyberOrg — Zero-dependency MCP Server, MCP App & Local Web Board.

Run modes:
  1. MCP stdio server (default, for Antigravity / Claude Code / Cursor / Codex):
       python server.py [--data-dir /path/to/data] [--project /path/to/project]
  2. Standalone local Web Board (for CLI/browser users):
       python server.py --web [--host 127.0.0.1] [--port 8765] [--project /path/to/project]
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import sys
from pathlib import Path
from typing import Any

PLUGIN_ROOT = Path(__file__).resolve().parent
APP_URI = "ui://cyber-org/board.html"
SERVER_VERSION = "1.3.0"

# Runtime configuration (set in main() from CLI args / env vars)
DATA_DIR: Path = Path(
    os.environ.get("CYBER_ORG_DATA_DIR")
    or os.environ.get("PLUGIN_DATA")
    or (Path.home() / ".cyber-org")
)
CLI_PROJECT_PATH: Path | None = None

DEFAULT_IGNORE_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
    "build",
    "_backups",
    ".next",
    "target",
}

MANIFEST_NAMES = {
    "README.md",
    "package.json",
    "pyproject.toml",
    "requirements.txt",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    "composer.json",
}


def _registry_path() -> Path:
    env_reg = os.environ.get("CYBER_ORG_REGISTRY")
    if env_reg:
        return Path(env_reg).expanduser().resolve()
    return DATA_DIR / "projects_registry.json"


def _load_registry() -> dict[str, Any]:
    reg_path = _registry_path()
    if reg_path.exists():
        try:
            data = json.loads(reg_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {"activeProject": "", "projects": []}


def _save_registry(reg: dict[str, Any]) -> None:
    reg_path = _registry_path()
    reg_path.parent.mkdir(parents=True, exist_ok=True)
    reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def register_project(project_root: Path, project_name: str | None = None, set_active: bool = True) -> None:
    if not (project_root / "PROJECT_MODULES.json").exists():
        return
    norm = str(project_root.resolve())
    norm_key = os.path.normcase(norm)
    name = project_name or project_root.name
    reg = _load_registry()
    items = [
        p
        for p in reg.get("projects", [])
        if isinstance(p, dict)
        and p.get("path")
        and os.path.normcase(str(Path(p["path"]).resolve())) != norm_key
    ]
    items.insert(0, {"path": norm, "name": name})
    reg["projects"] = items[:20]
    if set_active:
        reg["activeProject"] = norm
    _save_registry(reg)


def list_registered_projects() -> list[dict[str, str]]:
    reg = _load_registry()
    valid: list[dict[str, str]] = []
    seen_keys: set[str] = set()
    for p in reg.get("projects", []):
        raw_p = p.get("path", "") if isinstance(p, dict) else ""
        if not raw_p:
            continue
        pp = Path(raw_p)
        if pp.exists() and (pp / "PROJECT_MODULES.json").exists():
            resolved = str(pp.resolve())
            key = os.path.normcase(resolved)
            if key not in seen_keys:
                seen_keys.add(key)
                valid.append({"path": resolved, "name": p.get("name") or pp.name})
    return valid


def resolve_project(project_path: str | None, remember_if_explicit: bool = False) -> Path | None:
    if project_path and project_path.strip():
        p = Path(project_path).expanduser().resolve()
        if remember_if_explicit and (p / "PROJECT_MODULES.json").exists():
            register_project(p, set_active=True)
        return p
    if CLI_PROJECT_PATH is not None:
        return CLI_PROJECT_PATH
    env_p = os.environ.get("CYBER_ORG_PROJECT")
    if env_p:
        return Path(env_p).expanduser().resolve()
    cwd = Path.cwd()
    if (cwd / "PROJECT_MODULES.json").exists():
        return cwd
    reg = _load_registry()
    active = reg.get("activeProject")
    if active and (Path(active) / "PROJECT_MODULES.json").exists():
        return Path(active)
    projects = list_registered_projects()
    if projects:
        return Path(projects[0]["path"])
    return None


def require_project(project_path: str | None, remember_if_explicit: bool = False) -> Path:
    root = resolve_project(project_path, remember_if_explicit=remember_if_explicit)
    if root is None:
        raise ValueError(
            "未指定项目路径且尚未登记任何项目。请传入 projectPath，或先使用 org-bootstrap 初始化项目。"
        )
    return root


def load_ledger(project_root: Path) -> tuple[Path, dict[str, Any]]:
    ledger_path = project_root / "PROJECT_MODULES.json"
    if not ledger_path.exists():
        raise FileNotFoundError(f"未找到部门账本: {ledger_path}")
    data = json.loads(ledger_path.read_text(encoding="utf-8"))
    return ledger_path, data


def save_ledger(ledger_path: Path, data: dict[str, Any]) -> None:
    ledger_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _docs_root(data: dict[str, Any]) -> str:
    return str(data.get("docsRoot") or "docs").rstrip("/")


def _match_pattern(rel_path: str, pattern: str) -> bool:
    pat = pattern.replace("\\", "/").lstrip("./")
    if pat.endswith("/**"):
        prefix = pat[:-3]
        return rel_path == prefix or rel_path.startswith(prefix + "/")
    return fnmatch.fnmatch(rel_path, pat)


def _is_ignored(rel_path: str, ignore_globs: list[str]) -> bool:
    for g in ignore_globs:
        pat = g.replace("\\", "/")
        if pat.startswith("**/") and pat.endswith("/**"):
            seg = pat[3:-3]
            if f"/{seg}/" in f"/{rel_path}/":
                return True
        elif pat.startswith("**/"):
            if fnmatch.fnmatch(Path(rel_path).name, pat[3:]):
                return True
        elif fnmatch.fnmatch(rel_path, pat):
            return True
    return False


def check_boundaries_impl(project_root: Path, target_dept: str | None = None) -> dict[str, Any]:
    try:
        _, data = load_ledger(project_root)
    except Exception as exc:
        return {
            "ok": False,
            "error": str(exc),
            "scannedCount": 0,
            "departmentCount": 0,
            "conflicts": [],
            "unmapped": [],
            "missingPaths": [],
            "missingDocs": [],
            "dirtyOutsideDept": [],
        }

    depts = data.get("departments", [])
    scan_roots = data.get("scanRoots", [])
    ignore_globs = data.get("ignoreGlobs", [])

    all_files: list[str] = []
    for sr in scan_roots:
        base = project_root / sr
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(project_root).as_posix()
            if not _is_ignored(rel, ignore_globs):
                all_files.append(rel)

    conflicts: list[dict[str, Any]] = []
    unmapped: list[str] = []
    file_to_depts: dict[str, list[str]] = {}

    for rel in all_files:
        owners = [d["id"] for d in depts if any(_match_pattern(rel, pat) for pat in d.get("files", []))]
        file_to_depts[rel] = owners
        if len(owners) > 1:
            conflicts.append({"file": rel, "owners": owners})
        elif len(owners) == 0:
            unmapped.append(rel)

    missing_paths: list[dict[str, str]] = []
    missing_docs: list[dict[str, str]] = []
    for d in depts:
        for pat in d.get("files", []):
            if "*" in pat or "?" in pat:
                continue
            if not (project_root / pat).exists():
                missing_paths.append({"dept": d["id"], "path": pat})
        for key in ("docPath", "logPath"):
            p = d.get(key)
            if p and not (project_root / p).exists():
                missing_docs.append({"dept": d["id"], "kind": key, "path": p})

    dirty_outside: list[dict[str, Any]] = []
    if target_dept:
        dept_obj = next((d for d in depts if d["id"] == target_dept), None)
        if dept_obj:
            allowed = list(dept_obj.get("files", []))
            for key in ("docPath", "logPath"):
                if dept_obj.get(key):
                    allowed.append(dept_obj[key])
            try:
                res = subprocess.run(
                    ["git", "status", "--porcelain"],
                    cwd=str(project_root),
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                if res.returncode == 0:
                    for line in res.stdout.splitlines():
                        if len(line) < 4:
                            continue
                        raw = line[3:].strip()
                        if " -> " in raw:
                            raw = raw.split(" -> ", 1)[1].strip()
                        df = raw.replace("\\", "/")
                        in_scan = any(df.startswith(sr.rstrip("/") + "/") for sr in scan_roots)
                        if in_scan and not any(_match_pattern(df, pat) for pat in allowed):
                            dirty_outside.append({"file": df, "owners": file_to_depts.get(df, [])})
            except Exception:
                pass

    ok = (
        len(conflicts) == 0
        and len(unmapped) == 0
        and len(missing_docs) == 0
        and len(dirty_outside) == 0
    )
    return {
        "ok": ok,
        "scannedCount": len(all_files),
        "departmentCount": len(depts),
        "conflicts": conflicts,
        "unmapped": unmapped,
        "missingPaths": missing_paths,
        "missingDocs": missing_docs,
        "dirtyOutsideDept": dirty_outside,
    }


def find_dept(data: dict[str, Any], dept_ref: str) -> dict[str, Any] | None:
    ref = dept_ref.strip()
    for d in data.get("departments", []):
        if d.get("id") == ref or d.get("name") == ref:
            return d
    return None


def _resolve_layers(data: dict[str, Any]) -> list[dict[str, str]]:
    if isinstance(data.get("layers"), list) and data["layers"]:
        return data["layers"]
    seen: list[str] = []
    for d in data.get("departments", []):
        ly = d.get("layer") or "default"
        if ly not in seen:
            seen.append(ly)
    return [{"id": ly, "name": ly} for ly in seen]


def build_board_state(project_root: Path | None) -> dict[str, Any]:
    projects = list_registered_projects()
    if project_root is None:
        return {
            "initialized": False,
            "emptyRegistry": True,
            "projectPath": "",
            "projectName": "CyberOrg",
            "projects": projects,
            "layers": [],
            "departments": [],
            "boundaryHealth": {
                "ok": False,
                "scannedCount": 0,
                "departmentCount": 0,
                "conflicts": [],
                "unmapped": [],
                "missingDocs": [],
            },
            "changelogTail": "",
        }
    ledger_path = project_root / "PROJECT_MODULES.json"
    if not ledger_path.exists():
        return {
            "initialized": False,
            "emptyRegistry": False,
            "projectPath": str(project_root),
            "projectName": project_root.name,
            "projects": projects,
            "layers": [],
            "departments": [],
            "boundaryHealth": {
                "ok": False,
                "scannedCount": 0,
                "departmentCount": 0,
                "conflicts": [],
                "unmapped": [],
                "missingDocs": [],
            },
            "changelogTail": "",
        }
    _, data = load_ledger(project_root)
    proj_name = data.get("projectName", project_root.name)
    cur_key = os.path.normcase(str(project_root.resolve()))
    if not any(os.path.normcase(p["path"]) == cur_key for p in projects):
        register_project(project_root, proj_name, set_active=False)
        projects = list_registered_projects()
    health = check_boundaries_impl(project_root)
    docs_root = _docs_root(data)
    changelog_path = project_root / docs_root / "departments/CHANGELOG.md"
    changelog_tail = ""
    if changelog_path.exists():
        lines = changelog_path.read_text(encoding="utf-8").splitlines()
        changelog_tail = "\n".join(lines[-8:])
    return {
        "initialized": True,
        "emptyRegistry": False,
        "projectPath": str(project_root.resolve()),
        "projectName": proj_name,
        "version": data.get("version", 2),
        "projects": projects,
        "layers": _resolve_layers(data),
        "departments": data.get("departments", []),
        "boundaryHealth": health,
        "changelogTail": changelog_tail,
    }


def tool_scan_project_skeleton(args: dict[str, Any]) -> dict[str, Any]:
    root = require_project(args.get("projectPath"))
    max_depth = int(args.get("maxDepth", 3))
    if not root.exists():
        raise FileNotFoundError(f"项目目录不存在: {root}")

    already_init = (root / "PROJECT_MODULES.json").exists()
    manifests: list[str] = []
    dir_stats: dict[str, dict[str, Any]] = {}
    total_files = 0

    for current_root, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in DEFAULT_IGNORE_DIRS and not d.startswith("."))
        rel_dir = Path(current_root).relative_to(root).as_posix()
        depth = 0 if rel_dir == "." else len(rel_dir.split("/"))
        if depth > max_depth:
            dirs[:] = []
            continue

        visible_files = sorted(f for f in files if not f.startswith("."))
        for f in visible_files:
            total_files += 1
            rel_file = f if rel_dir == "." else f"{rel_dir}/{f}"
            if f in MANIFEST_NAMES and depth <= 2:
                manifests.append(rel_file)

        if rel_dir != "." or visible_files:
            dir_stats[rel_dir] = {
                "path": rel_dir,
                "fileCount": len(visible_files),
                "sampleFiles": visible_files[:8],
            }

    result = {
        "projectPath": str(root),
        "projectName": root.name,
        "alreadyInitialized": already_init,
        "isEmpty": total_files == 0,
        "totalTopFiles": total_files,
        "manifests": manifests,
        "directories": list(dir_stats.values())[:60],
    }
    mode_hint = "已有代码项目" if total_files > 0 else "空项目"
    msg = (
        f"扫描完成（{mode_hint}）：{root} | 发现 {len(dir_stats)} 个目录、"
        f"{len(manifests)} 个清单/说明文件（alreadyInitialized={already_init}）。"
    )
    return {"content": [{"type": "text", "text": msg}], "structuredContent": result}


def _default_rule_text(project_path_str: str) -> str:
    return (
        "# 项目研发部门制度（CyberOrg）\n\n"
        "> **【任何对话开局必读】**：在本项目开启的**任何对话**（无论是方案商讨、功能调研、Debug 还是开发），"
        f"首轮必须先读取根目录 `PROJECT_MODULES.json` 并调用 `open_org_board(projectPath=\"{project_path_str}\")` "
        "了解当前部门结构与职责边界，再结合对应部门进行讨论或执行前台分诊。\n\n"
        "- **部门账本**：所有部门职责与文件归属以 `PROJECT_MODULES.json` 为唯一真相源。\n"
        "- **前台分诊**：单部门小需求直接走 `dept-dev`；2 部门小联调走轻量 Subagent；≥3 个部门或改公共契约走 `pmo-dispatch`。\n"
        "- **审批门控**：在并发多 Agent 模式下，拉起（add）与裁撤（kill）临时专员前须先征得用户同意。\n"
        "- **单部门开发**：只读取目标部门边界卡与排坑日志，严禁越界修改其他部门文件。\n"
        "- **完工收尾**：必须调用 `check_boundaries` 校验边界并调用 `append_dept_log` 写入开发/Debug 日志。\n"
    )


def tool_init_org_ledger(args: dict[str, Any]) -> dict[str, Any]:
    root = require_project(args.get("projectPath"))
    root.mkdir(parents=True, exist_ok=True)
    ledger_path = root / "PROJECT_MODULES.json"
    if ledger_path.exists() and not args.get("overwrite", False):
        raise ValueError(f"{ledger_path} 已存在（如需覆盖请传 overwrite=true，或改用 reorg_dept）。")

    docs_root = str(args.get("docsRoot") or "docs").strip().rstrip("/")
    layers = args.get("layers") or [
        {"id": "platform", "name": "公共底座 / 中台"},
        {"id": "business", "name": "垂直业务模块"},
    ]
    scan_roots = args.get("scanRoots") or []
    ignore_globs = args.get("ignoreGlobs") or [
        "**/__pycache__/**",
        "**/*.pyc",
        "**/node_modules/**",
        "**/.venv/**",
        "**/dist/**",
    ]
    target_agents = args.get("targetAgents") or ["antigravity", "generic"]

    raw_depts = args.get("departments") or []
    depts: list[dict[str, Any]] = []
    layer_name_map = {ly["id"]: ly["name"] for ly in layers}
    today = dt.date.today().isoformat()

    (root / docs_root / "departments/_archive").mkdir(parents=True, exist_ok=True)
    (root / docs_root / "logs").mkdir(parents=True, exist_ok=True)
    (root / docs_root / "rfcs").mkdir(parents=True, exist_ok=True)

    for d in raw_depts:
        did = d["id"]
        doc_rel = d.get("docPath") or f"{docs_root}/departments/{did}.md"
        log_rel = d.get("logPath") or f"{docs_root}/logs/{did}.md"
        dept_obj = {
            "id": did,
            "name": d["name"],
            "parent": d.get("parent", "root"),
            "layer": d.get("layer", layers[0]["id"]),
            "status": "idle",
            "owner": "",
            "summary": d.get("summary", ""),
            "docPath": doc_rel,
            "logPath": log_rel,
            "exposes": d.get("exposes", []),
            "consumes": d.get("consumes", []),
            "files": d.get("files", []),
        }
        depts.append(dept_obj)

        doc_path = root / doc_rel
        doc_path.parent.mkdir(parents=True, exist_ok=True)
        exposes_md = "\n".join(f"- {x}" for x in dept_obj["exposes"]) or "- （暂无）"
        consumes_md = "\n".join(f"- {x}" for x in dept_obj["consumes"]) or "- （无外部依赖）"
        files_md = "\n".join(f"- `{x}`" for x in dept_obj["files"]) or "- （待补充）"
        doc_path.write_text(
            f"# {dept_obj['name']}\n\n"
            f"- **部门 ID**：`{did}`\n"
            f"- **所属层级**：{layer_name_map.get(dept_obj['layer'], dept_obj['layer'])}\n"
            f"- **核心职责**：{dept_obj['summary']}\n\n"
            f"## 对外暴露契约（exposes）\n{exposes_md}\n\n"
            f"## 依赖上游（consumes）\n{consumes_md}\n\n"
            f"## 归属文件清单（仅可修改以下范围）\n{files_md}\n\n"
            "## 注意事项\n"
            "- 严禁越界修改其他部门文件；若需求触发跨部门共享能力，须先走 `pmo-dispatch` 或 `org-reorg`。\n",
            encoding="utf-8",
        )

        log_path = root / log_rel
        log_path.parent.mkdir(parents=True, exist_ok=True)
        if not log_path.exists():
            log_path.write_text(
                f"# {dept_obj['name']} · 开发与排坑日志\n\n"
                f"## {today} | init | 建制初始化\n"
                f"- **改动**：完成 `{did}` 部门边界卡初始化。\n"
                "- **排坑/决策**：与用户确认架构分工。\n"
                "- **验证**：由 `init_org_ledger` 初始化。\n",
                encoding="utf-8",
            )

    changelog_path = root / docs_root / "departments/CHANGELOG.md"
    changelog_path.write_text(
        "# 部门架构变更日志（CHANGELOG）\n\n"
        "| 日期 | 变更类型 | 涉及部门 | 变更说明 |\n"
        "| :--- | :--- | :--- | :--- |\n"
        f"| {today} | 初始化 | 全公司（{len(depts)} 个部门） | 商谈确认初始组织架构并完成建制。 |\n",
        encoding="utf-8",
    )
    rfc_readme = root / docs_root / "rfcs/README.md"
    if not rfc_readme.exists():
        rfc_readme.write_text(
            "# 跨部门变更契约目录（RFCs）\n\n跨部门需求先在此沉淀 1 页纸契约再施工。\n",
            encoding="utf-8",
        )

    rule_text = _default_rule_text(root.resolve().as_posix())
    if "antigravity" in target_agents:
        rule_path = root / ".agents/rules/project-architecture.md"
        if not rule_path.exists():
            rule_path.parent.mkdir(parents=True, exist_ok=True)
            rule_path.write_text(rule_text, encoding="utf-8")
    if "generic" in target_agents or "claude" in target_agents or "cursor" in target_agents:
        agents_md = root / "AGENTS.md"
        if not agents_md.exists():
            agents_md.write_text(rule_text, encoding="utf-8")

    ledger_data = {
        "version": 2,
        "projectName": args.get("projectName") or root.name,
        "docsRoot": docs_root,
        "layers": layers,
        "scanRoots": scan_roots,
        "ignoreGlobs": ignore_globs,
        "departments": depts,
    }
    save_ledger(ledger_path, ledger_data)
    register_project(root, ledger_data["projectName"], set_active=True)

    health = check_boundaries_impl(root)
    return {
        "content": [
            {
                "type": "text",
                "text": f"已为「{ledger_data['projectName']}」初始化 {len(depts)} 个部门！边界检查: {'通过' if health['ok'] else '发现冲突/未映射文件'}。",
            }
        ],
        "structuredContent": {"board": build_board_state(root), "boundaryHealth": health},
    }


def tool_open_org_board(args: dict[str, Any]) -> dict[str, Any]:
    root = resolve_project(args.get("projectPath"), remember_if_explicit=True)
    state = build_board_state(root)
    if not state["initialized"]:
        if state.get("emptyRegistry"):
            msg = "尚未登记任何项目。请在对话中对 Agent 说「用 org-bootstrap 规划当前项目架构」，或在看板中输入项目路径。"
        else:
            msg = f"项目 {root} 尚未建立部门账本（PROJECT_MODULES.json）。请先按 org-bootstrap 扫描项目或与用户商谈划分部门。"
        return {
            "content": [{"type": "text", "text": msg}],
            "structuredContent": state,
        }
    depts = state["departments"]
    working = [d["name"] for d in depts if d.get("status") == "working"]
    health = state["boundaryHealth"]
    summary = (
        f"已加载「{state['projectName']}」部门看板（共 {len(depts)} 个部门，"
        f"开发中 {len(working)} 个；边界检查: {'通过' if health['ok'] else '发现问题'}，"
        f"扫描 {health['scannedCount']} 个源码文件）。"
    )
    return {
        "content": [{"type": "text", "text": summary}],
        "structuredContent": state,
    }


def tool_set_dept_status(args: dict[str, Any]) -> dict[str, Any]:
    root = require_project(args.get("projectPath"), remember_if_explicit=True)
    ledger_path, data = load_ledger(root)
    dept = find_dept(data, args["deptId"])
    if not dept:
        raise ValueError(f"未找到部门: {args['deptId']}")
    status = args["status"]
    if status not in ("idle", "working", "blocked"):
        raise ValueError("status 必须是 idle / working / blocked")
    dept["status"] = status
    if "owner" in args and args["owner"] is not None:
        dept["owner"] = args["owner"]
    if "summary" in args and args["summary"]:
        dept["summary"] = args["summary"]
    save_ledger(ledger_path, data)
    return {
        "content": [{"type": "text", "text": f"已将【{dept['name']}】状态更新为 {status}。"}],
        "structuredContent": {"department": dept, "board": build_board_state(root)},
    }


def tool_append_dept_log(args: dict[str, Any]) -> dict[str, Any]:
    root = require_project(args.get("projectPath"), remember_if_explicit=True)
    _, data = load_ledger(root)
    dept = find_dept(data, args["deptId"])
    if not dept:
        raise ValueError(f"未找到部门: {args['deptId']}")
    docs_root = _docs_root(data)
    log_rel = dept.get("logPath") or f"{docs_root}/logs/{dept['id']}.md"
    log_path = root / log_rel
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if not log_path.exists():
        log_path.write_text(f"# {dept['name']} · 开发与排坑日志\n\n", encoding="utf-8")

    today = dt.date.today().isoformat()
    log_type = args.get("logType", "feature")
    title = args.get("title", "开发记录")
    changes = args["changes"]
    pitfall = args.get("pitfall", "无特殊踩坑")
    verified = args.get("verified", "已通过边界检查")

    entry = (
        f"\n## {today} | {log_type} | {title}\n"
        f"- **改动**：{changes}\n"
        f"- **排坑/决策**：{pitfall}\n"
        f"- **验证**：{verified}\n"
    )
    with log_path.open("a", encoding="utf-8") as f:
        f.write(entry)
    return {
        "content": [{"type": "text", "text": f"已追加日志到 {log_rel}"}],
        "structuredContent": {"logPath": log_rel, "entry": entry.strip()},
    }


def tool_check_boundaries(args: dict[str, Any]) -> dict[str, Any]:
    root = require_project(args.get("projectPath"))
    res = check_boundaries_impl(root, target_dept=args.get("deptId"))
    msg = (
        f"扫描 {res['scannedCount']} 个文件 / {res['departmentCount']} 个部门 | "
        f"冲突: {len(res['conflicts'])} | 未映射: {len(res['unmapped'])} | "
        f"缺失文档: {len(res['missingDocs'])} | 越界脏文件: {len(res['dirtyOutsideDept'])}"
    )
    return {
        "content": [{"type": "text", "text": msg}],
        "structuredContent": res,
    }


def tool_reorg_dept(args: dict[str, Any]) -> dict[str, Any]:
    root = require_project(args.get("projectPath"), remember_if_explicit=True)
    ledger_path, data = load_ledger(root)
    docs_root = _docs_root(data)
    action = args["action"]
    depts: list[dict[str, Any]] = data.get("departments", [])
    today = dt.date.today().isoformat()

    if action == "add":
        dept_id = args["deptId"]
        if find_dept(data, dept_id):
            raise ValueError(f"部门已存在: {dept_id}")
        doc_rel = f"{docs_root}/departments/{dept_id}.md"
        log_rel = f"{docs_root}/logs/{dept_id}.md"
        layers = _resolve_layers(data)
        default_layer = layers[0]["id"] if layers else "business"
        new_dept = {
            "id": dept_id,
            "name": args["name"],
            "parent": args.get("parent", "root"),
            "layer": args.get("layer", default_layer),
            "status": "idle",
            "owner": "",
            "summary": args.get("summary", ""),
            "docPath": doc_rel,
            "logPath": log_rel,
            "exposes": args.get("exposes", []),
            "consumes": args.get("consumes", []),
            "files": args.get("files", []),
        }
        depts.append(new_dept)
        (root / doc_rel).parent.mkdir(parents=True, exist_ok=True)
        (root / doc_rel).write_text(
            f"# {new_dept['name']}\n\n- **部门 ID**：`{dept_id}`\n- **核心职责**：{new_dept['summary']}\n",
            encoding="utf-8",
        )
        (root / log_rel).parent.mkdir(parents=True, exist_ok=True)
        (root / log_rel).write_text(f"# {new_dept['name']} · 开发与排坑日志\n", encoding="utf-8")
        note = args.get("reason", f"新增部门 {new_dept['name']}")
    elif action == "update":
        dept = find_dept(data, args["deptId"])
        if not dept:
            raise ValueError(f"未找到部门: {args['deptId']}")
        for k in ("name", "layer", "summary", "files", "exposes", "consumes"):
            if k in args and args[k] is not None:
                dept[k] = args[k]
        note = args.get("reason", f"更新部门 {dept['name']} 职责或文件归属")
    elif action == "archive":
        dept = find_dept(data, args["deptId"])
        if not dept:
            raise ValueError(f"未找到部门: {args['deptId']}")
        if dept.get("status") == "working":
            raise ValueError(f"部门 {dept['id']} 正在开发中(working)，请先冻结后再归档")
        doc_path = root / dept["docPath"]
        if doc_path.exists():
            archive_dir = root / docs_root / "departments/_archive"
            archive_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(doc_path), str(archive_dir / doc_path.name))
        data["departments"] = [d for d in depts if d["id"] != dept["id"]]
        note = args.get("reason", f"归档移除部门 {dept['name']}")
    else:
        raise ValueError("action 必须是 add / update / archive")

    save_ledger(ledger_path, data)
    changelog_path = root / docs_root / "departments/CHANGELOG.md"
    if changelog_path.exists():
        with changelog_path.open("a", encoding="utf-8") as f:
            f.write(f"| {today} | {action} | {args['deptId']} | {note} |\n")

    health = check_boundaries_impl(root)
    return {
        "content": [
            {
                "type": "text",
                "text": f"架构变更({action})已完成：{note}。边界检查: {'通过' if health['ok'] else '需处理冲突/未映射文件'}",
            }
        ],
        "structuredContent": {"board": build_board_state(root), "boundaryHealth": health},
    }


def tool_app_get_dept_detail(args: dict[str, Any]) -> dict[str, Any]:
    root = require_project(args.get("projectPath"))
    _, data = load_ledger(root)
    dept = find_dept(data, args["deptId"])
    if not dept:
        raise ValueError(f"未找到部门: {args['deptId']}")
    doc_text = ""
    log_text = ""
    if dept.get("docPath") and (root / dept["docPath"]).exists():
        doc_text = (root / dept["docPath"]).read_text(encoding="utf-8")
    if dept.get("logPath") and (root / dept["logPath"]).exists():
        lines = (root / dept["logPath"]).read_text(encoding="utf-8").splitlines()
        log_text = "\n".join(lines[-40:])
    return {
        "content": [{"type": "text", "text": f"Loaded {dept['id']}"}],
        "structuredContent": {"department": dept, "docText": doc_text, "logText": log_text},
    }


def _compute_ledger_stamp(project_root: Path | None) -> str:
    if project_root is None:
        return "empty"
    ledger_path = project_root / "PROJECT_MODULES.json"
    if not ledger_path.exists():
        return f"missing:{project_root}"
    stat = ledger_path.stat()
    stamp = f"{project_root}|{stat.st_mtime_ns}:{stat.st_size}"
    try:
        data = json.loads(ledger_path.read_text(encoding="utf-8"))
        docs_root = _docs_root(data)
        cl = project_root / docs_root / "departments/CHANGELOG.md"
        if cl.exists():
            cs = cl.stat()
            stamp += f"|{cs.st_mtime_ns}:{cs.st_size}"
        for d in data.get("departments", []):
            lp = d.get("logPath")
            if lp and (project_root / lp).exists():
                ls = (project_root / lp).stat()
                stamp += f"|{d['id']}:{ls.st_mtime_ns}"
    except Exception:
        pass
    return stamp


def tool_app_poll_board(args: dict[str, Any]) -> dict[str, Any]:
    root = resolve_project(args.get("projectPath"))
    last_stamp = str(args.get("lastStamp") or "")
    current_stamp = _compute_ledger_stamp(root)
    if last_stamp and current_stamp == last_stamp:
        return {
            "content": [{"type": "text", "text": "unchanged"}],
            "structuredContent": {"changed": False, "stamp": current_stamp},
        }
    state = build_board_state(root)
    return {
        "content": [{"type": "text", "text": "changed"}],
        "structuredContent": {"changed": True, "stamp": current_stamp, "board": state},
    }


def tool_app_switch_project(args: dict[str, Any]) -> dict[str, Any]:
    root = require_project(args.get("projectPath"), remember_if_explicit=True)
    if (root / "PROJECT_MODULES.json").exists():
        _, data = load_ledger(root)
        register_project(root, data.get("projectName", root.name), set_active=True)
    state = build_board_state(root)
    return {
        "content": [{"type": "text", "text": f"Switched to {state['projectName']}"}],
        "structuredContent": {"board": state, "stamp": _compute_ledger_stamp(root)},
    }


TOOLS = [
    {
        "name": "scan_project_skeleton",
        "description": "Lightweight read-only scan of directory structure, file counts, and manifests (README/package.json/pyproject.toml) to propose a department architecture.",
        "inputSchema": {
            "type": "object",
            "required": ["projectPath"],
            "properties": {
                "projectPath": {"type": "string", "description": "Absolute path to the project root"},
                "maxDepth": {"type": "integer", "description": "Maximum directory depth (default 3)"},
            },
        },
    },
    {
        "name": "init_org_ledger",
        "description": "Initialize PROJECT_MODULES.json, agent rules, department boundary cards, and logs after user confirms the architecture.",
        "inputSchema": {
            "type": "object",
            "required": ["projectPath", "departments"],
            "properties": {
                "projectPath": {"type": "string"},
                "projectName": {"type": "string"},
                "docsRoot": {"type": "string", "description": "Relative docs directory (default: docs)"},
                "targetAgents": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["antigravity", "generic", "claude", "cursor"]},
                    "description": "Which agent rule files to generate (default: ['antigravity', 'generic'])",
                },
                "layers": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["id", "name"],
                        "properties": {"id": {"type": "string"}, "name": {"type": "string"}},
                    },
                },
                "scanRoots": {"type": "array", "items": {"type": "string"}},
                "departments": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["id", "name", "layer", "summary", "files"],
                        "properties": {
                            "id": {"type": "string"},
                            "name": {"type": "string"},
                            "layer": {"type": "string"},
                            "summary": {"type": "string"},
                            "files": {"type": "array", "items": {"type": "string"}},
                            "exposes": {"type": "array", "items": {"type": "string"}},
                            "consumes": {"type": "array", "items": {"type": "string"}},
                        },
                    },
                },
                "overwrite": {"type": "boolean"},
            },
        },
    },
    {
        "name": "open_org_board",
        "title": "CyberOrg Board",
        "description": "Open the interactive department architecture board showing live status, file boundaries, recent logs, and boundary health.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "projectPath": {"type": "string", "description": "Absolute path to project root (optional)"}
            },
        },
        "_meta": {
            "ui": {"resourceUri": APP_URI},
            "com.google.antigravity/ui": {
                "entrypoints": [
                    {"type": "aux_pane", "title": "CyberOrg"},
                    {"type": "global", "title": "CyberOrg"},
                ]
            },
        },
    },
    {
        "name": "set_dept_status",
        "description": "Update a department's live status (idle / working / blocked), owner, or summary.",
        "inputSchema": {
            "type": "object",
            "required": ["deptId", "status"],
            "properties": {
                "deptId": {"type": "string"},
                "status": {"type": "string", "enum": ["idle", "working", "blocked"]},
                "owner": {"type": "string"},
                "summary": {"type": "string"},
                "projectPath": {"type": "string"},
            },
        },
    },
    {
        "name": "append_dept_log",
        "description": "Append a structured dev/debug log entry to a department's log file.",
        "inputSchema": {
            "type": "object",
            "required": ["deptId", "changes"],
            "properties": {
                "deptId": {"type": "string"},
                "logType": {"type": "string", "enum": ["feature", "bugfix", "refactor", "reorg"]},
                "title": {"type": "string"},
                "changes": {"type": "string"},
                "pitfall": {"type": "string"},
                "verified": {"type": "string"},
                "projectPath": {"type": "string"},
            },
        },
    },
    {
        "name": "check_boundaries",
        "description": "Check file-ownership boundaries (overlaps, unmapped new files, missing docs, and git dirty files outside target dept).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "deptId": {"type": "string"},
                "projectPath": {"type": "string"},
            },
        },
    },
    {
        "name": "reorg_dept",
        "description": "Restructure departments (add / update / archive), updating PROJECT_MODULES.json and CHANGELOG.md.",
        "inputSchema": {
            "type": "object",
            "required": ["action", "deptId"],
            "properties": {
                "action": {"type": "string", "enum": ["add", "update", "archive"]},
                "deptId": {"type": "string"},
                "name": {"type": "string"},
                "layer": {"type": "string"},
                "summary": {"type": "string"},
                "files": {"type": "array", "items": {"type": "string"}},
                "exposes": {"type": "array", "items": {"type": "string"}},
                "consumes": {"type": "array", "items": {"type": "string"}},
                "reason": {"type": "string"},
                "projectPath": {"type": "string"},
            },
        },
    },
    {
        "name": "app_get_board_state",
        "description": "App-only refresh board state and boundary health.",
        "inputSchema": {"type": "object", "properties": {"projectPath": {"type": "string"}}},
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "app_get_dept_detail",
        "description": "App-only read department doc and recent logs.",
        "inputSchema": {
            "type": "object",
            "required": ["deptId"],
            "properties": {"deptId": {"type": "string"}, "projectPath": {"type": "string"}},
        },
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "app_set_dept_status",
        "description": "App-only toggle department status from UI.",
        "inputSchema": {
            "type": "object",
            "required": ["deptId", "status"],
            "properties": {
                "deptId": {"type": "string"},
                "status": {"type": "string", "enum": ["idle", "working", "blocked"]},
                "projectPath": {"type": "string"},
            },
        },
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "app_poll_board",
        "description": "App-only lightweight poll for real-time board status & log updates.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "lastStamp": {"type": "string"},
                "projectPath": {"type": "string"},
            },
        },
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "app_switch_project",
        "description": "App-only switch or register a project from the UI.",
        "inputSchema": {
            "type": "object",
            "required": ["projectPath"],
            "properties": {"projectPath": {"type": "string"}},
        },
        "_meta": {"ui": {"visibility": ["app"]}},
    },
]


def dispatch_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "scan_project_skeleton":
        return tool_scan_project_skeleton(args)
    if name == "init_org_ledger":
        return tool_init_org_ledger(args)
    if name in ("open_org_board", "app_get_board_state"):
        return tool_open_org_board(args)
    if name in ("set_dept_status", "app_set_dept_status"):
        return tool_set_dept_status(args)
    if name == "append_dept_log":
        return tool_append_dept_log(args)
    if name == "check_boundaries":
        return tool_check_boundaries(args)
    if name == "reorg_dept":
        return tool_reorg_dept(args)
    if name == "app_get_dept_detail":
        return tool_app_get_dept_detail(args)
    if name == "app_poll_board":
        return tool_app_poll_board(args)
    if name == "app_switch_project":
        return tool_app_switch_project(args)
    raise ValueError(f"Unknown tool: {name}")


def send_response(msg: dict[str, Any]) -> None:
    raw = (json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8")
    sys.stdout.buffer.write(raw)
    sys.stdout.buffer.flush()


def handle_request(req: dict[str, Any]) -> None:
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if req_id is None:
        return

    try:
        if method == "initialize":
            result = {
                "protocolVersion": params.get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {"name": "CyberOrg", "version": SERVER_VERSION},
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            tool_name = params.get("name", "")
            tool_args = params.get("arguments") or {}
            result = dispatch_tool(tool_name, tool_args)
        elif method == "resources/list":
            result = {
                "resources": [
                    {
                        "uri": APP_URI,
                        "name": "CyberOrg Board",
                        "mimeType": "text/html;profile=mcp-app",
                    }
                ]
            }
        elif method == "resources/read":
            uri = params.get("uri", "")
            if uri != APP_URI:
                raise ValueError(f"Unknown resource: {uri}")
            html = (PLUGIN_ROOT / "ui.html").read_text(encoding="utf-8")
            result = {
                "contents": [
                    {
                        "uri": APP_URI,
                        "mimeType": "text/html;profile=mcp-app",
                        "text": html,
                        "_meta": {"ui": {"prefersBorder": False}},
                    }
                ]
            }
        else:
            send_response({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            })
            return

        send_response({"jsonrpc": "2.0", "id": req_id, "result": result})
    except Exception as exc:
        if method == "tools/call":
            send_response({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            })
        else:
            send_response({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32000, "message": str(exc)},
            })


def run_stdio_server() -> None:
    while True:
        line_bytes = sys.stdin.buffer.readline()
        if not line_bytes:
            break
        line = line_bytes.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        handle_request(req)


class BoardServer(http.server.ThreadingHTTPServer):
    def server_bind(self) -> None:
        """Use the bound address directly, so offline startup never waits for reverse DNS."""
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def run_web_server(host: str, port: int) -> None:
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path in ("/", "/index.html"):
                html = (PLUGIN_ROOT / "ui.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)
            elif self.path == "/healthz":
                self._send_json(200, {"ok": True, "version": SERVER_VERSION})
            else:
                self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:
            if self.path != "/api/tool":
                self._send_json(404, {"error": "Not found"})
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                body = json.loads(raw.decode("utf-8"))
                tool_name = body.get("name", "")
                tool_args = body.get("arguments") or {}
                res = dispatch_tool(tool_name, tool_args)
                self._send_json(200, res)
            except Exception as exc:
                self._send_json(400, {"isError": True, "error": str(exc)})

    httpd = BoardServer((host, port), Handler)
    print(f"CyberOrg Web Board running at http://{host}:{httpd.server_port}", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


def main(argv: list[str] | None = None) -> None:
    global DATA_DIR, CLI_PROJECT_PATH
    parser = argparse.ArgumentParser(description="CyberOrg MCP Server & Web Board")
    parser.add_argument("--data-dir", default=None, help="Directory to store projects_registry.json")
    parser.add_argument("--project", default=None, help="Default project root path")
    parser.add_argument("--web", action="store_true", help="Run standalone local HTTP Web Board")
    parser.add_argument("--host", default="127.0.0.1", help="HTTP bind host for --web (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="HTTP port for --web (default 8765)")
    args = parser.parse_args(argv)

    if args.data_dir:
        DATA_DIR = Path(args.data_dir).expanduser().resolve()
    if args.project:
        CLI_PROJECT_PATH = Path(args.project).expanduser().resolve()

    if args.web:
        run_web_server(args.host, args.port)
    else:
        run_stdio_server()


if __name__ == "__main__":
    main()
