"""Generate an offline Doubao Work handoff without editing private client data."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
from html import escape
from io import BytesIO
from pathlib import Path
from typing import Final
from zipfile import ZipFile, ZipInfo

_SKILLS: Final = {
    "org-bootstrap": "规划分工",
    "dept-dev": "处理单个部门的任务",
    "pmo-dispatch": "协调多个部门",
    "org-reorg": "调整文件归属",
}
_OPEN: Final = "在豆包工作电脑版进入「插件·技能·伙伴」→「插件」→「添加」→「新建自定义连接器」。"
_SAVE: Final = "保存并启用插件。新建一个本地工作任务，选择 cyber_org，发送下方的验证请求。"
_VERIFY: Final = "请实际调用 cyber_org 的 open_org_board，只报告是否连接成功和项目是否已初始化，不创建账本。"
_UPLOAD: Final = "在「技能」→「添加」→「上传技能」中，按需选择 skills 下对应的文件夹。若窗口要求压缩包，选择同名 ZIP。"
_HELP: Final = "https://www.doubao.com/work/docs/zh-cn/articles/"


class ConnectorError(ValueError):
    """The connector form requires a single line of text in each field."""


def connector_fields(entry: dict[str, object]) -> dict[str, str]:
    """Return the desktop form values. The executable occupies its own field."""
    command, args = entry.get("command"), entry.get("args")
    if not (
        isinstance(command, str) and command.strip() and isinstance(args, list)
        and all(isinstance(part, str) and not any(c in part for c in "\x00\r\n")
                for part in [command, *args])
    ):
        raise ConnectorError("豆包连接器需要有效的运行命令和单行参数。")
    return {
        "name": "cyber_org",
        "transport": "STDIO",
        "command": command,
        "args": subprocess.list2cmdline(args) if os.name == "nt" else shlex.join(args),
        "env": "",
    }


def _page(fields: dict[str, str]) -> str:
    """Keep the copy controls local, with manual selection if clipboard access fails."""
    def field(key: str, label: str, value: str) -> str:
        return f"""<div class="row">
<div><label for="{key}">{label}</label> <output role="status" aria-live="polite"></output></div>
<textarea id="{key}" readonly rows="2" spellcheck="false">{escape(value)}</textarea>
<button type="button" aria-label="复制{label}" data-copy="{key}">复制</button></div>"""

    links = "".join(f'<li><a href="{name}.zip" download>{title} · {name}.zip</a></li>'
                    for name, title in _SKILLS.items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="用本机生成的连接信息将 CyberOrg 添加到豆包工作。">
<title>在豆包工作中启用 CyberOrg</title>
<style>
:root{{--bg:#f8fafc;--panel:#fff;--text:#0f172a;--line:#cbd5e1;--accent:#0369a1;color-scheme:light dark}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0f172a;--panel:#1e293b;--text:#e2e8f0;--line:#334155;--accent:#38bdf8}}}}
body{{background:var(--bg);color:var(--text);font:16px/1.5 system-ui,sans-serif;margin:0}}
main{{max-width:720px;margin:auto;padding:24px 16px}}
h1{{font-size:24px;margin:0}} h2,summary{{font-size:20px;margin:16px 0 8px}}
p{{margin:8px 0 16px}} a,button,output{{color:var(--accent)}}
.row{{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 8px;align-items:center;margin:12px 0}}
.row div{{grid-column:1/-1}}label{{font-weight:600}}
textarea,button{{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:8px 12px}}
textarea{{width:100%;box-sizing:border-box;field-sizing:content;min-height:44px;resize:vertical;color:inherit;font:14px/1.5 monospace}}
button,summary{{font:inherit;font-weight:600;cursor:pointer;min-height:44px}}
button:hover,summary:hover{{text-decoration:underline}}
output{{font-size:14px}}details{{border-top:1px solid var(--line);margin-top:16px}}
li{{padding-bottom:12px;overflow-wrap:anywhere}}a{{text-underline-offset:4px}}
</style></head><body><main>
<h1>在豆包工作中启用 CyberOrg</h1>
<h2>1. 添加本地连接器</h2>
<p>{_OPEN}选择传输类型 <strong>STDIO</strong>，环境变量留空。</p>
{field("name", "服务器名称", fields["name"])}
{field("command", "运行命令", fields["command"])}
{field("args", "参数", fields["args"])}
<h2>2. 确认连接</h2>
<p>{_SAVE}</p>
{field("verify", "验证请求", _VERIFY)}
<p>如果工具返回「尚未建制」，说明服务已响应，项目还没有账本。</p>
<details><summary>可选 · 添加工作技能</summary><p>{_UPLOAD}</p><ul>{links}</ul></details>
</main><script>
for (const button of document.querySelectorAll("button[data-copy]")) {{
  button.addEventListener("click", async () => {{
    const box = document.getElementById(button.dataset.copy);
    const statusLine = button.parentElement.querySelector("output");
    for (const other of document.querySelectorAll("output")) other.textContent = "";
    try {{
      await navigator.clipboard.writeText(box.value);
      statusLine.textContent = "已复制" + box.labels[0].textContent;
    }} catch {{
      box.focus();
      box.select();
      statusLine.textContent = "已选中文本，请按 Ctrl+C 或 ⌘C 复制。";
    }}
  }});
}}
</script></body></html>
"""


def artifacts(entry: dict[str, object], skills: Path) -> dict[str, bytes]:
    """Return only CyberOrg's own launch fields and bundled, known skill files."""
    fields = connector_fields(entry)
    config = {"mcpServers": {"cyber_org": {"command": entry["command"], "args": entry["args"]}}}
    guide = f"""# 在豆包工作中启用 CyberOrg

打开同目录的 index.html 可逐项复制。本机文件已就绪，仍需在豆包工作中保存并验证。

1. {_OPEN}
2. 服务器名称填 cyber_org，传输类型选 STDIO，环境变量留空。运行命令和参数分别复制一行。

运行命令

    {fields["command"]}

参数

    {fields["args"]}

3. {_SAVE}

> {_VERIFY}

4. {_UPLOAD}

升级后请核对命令与参数。卸载前，请在豆包工作中移除对应的连接器和已导入技能。

[豆包工作插件帮助]({_HELP}705018132598-plugins) · [使用技能]({_HELP}081010973544)
"""
    files = {
        "README.md": guide.encode(),
        "index.html": _page(fields).encode(),
        "connector.json": (json.dumps(config, ensure_ascii=False, indent=2) + "\n").encode(),
    }
    files.update(skill_exports(skills))
    return files


def skill_exports(skills: Path) -> dict[str, bytes]:
    """Portable skill downloads for clients that require interactive imports."""
    files: dict[str, bytes] = {}
    for name in _SKILLS:
        content = (skills / name / "SKILL.md").read_bytes()
        files[f"skills/{name}/SKILL.md"] = content
        with BytesIO() as buffer:
            with ZipFile(buffer, "w") as archive:
                info = ZipInfo("SKILL.md")
                info.create_system = 3
                archive.writestr(info, content)
            files[f"{name}.zip"] = buffer.getvalue()
    return files
