# CyberOrg — 零依赖 AI 研发部门架构引擎（MCP Server + 实时看板）

[English](./README_EN.md) | 简体中文

**CyberOrg** 用一份 JSON 账本和一组 Markdown 文档记录代码归属、接口约定和开发经验。Python 服务提供 MCP 工具与本地看板，AI 编程客户端负责调度 Agent、修改代码和运行测试。运行时仅需 Python 3.10 及以上版本的标准库。

## 一句话安装

打开 WorkBuddy、豆包工作、Codex 或 Claude Code 的本地会话，复制下面这句话发给助手。

~~~text
请为我安装 CyberOrg，按照 https://raw.githubusercontent.com/shoswaller/CyberOrg/main/install.md 操作，只配置当前客户端，完成后帮我验证连接。
~~~

助手需要能访问 GitHub、运行本机程序并保存配置。遇到授权提示时，请核对应用和路径后确认。**豆包工作还需要在客户端中添加连接器并导入技能**，安装器会准备好可复制的参数和技能文件。安装不会为你的业务项目创建账本。

查看 [安装说明](install.md)、[四端连接指南](docs/clients.md) 和 [v1.3.0 实测记录](docs/validation-v1.3.0.md)。需要维护时，可以把 [升级与修复](upgrade.md) 或 [安全卸载](uninstall.md) 链接发给助手。

## 先看一个能运行的项目

在仓库根目录启动示例看板，浏览器访问 [本地看板](http://127.0.0.1:8765)。按 Ctrl+C 停止服务。

```bash
python server.py --web --project examples/gps-quality-demo --data-dir examples/gps-quality-demo/.cyber-org
```

[GPS 采样质量示例](examples/gps-quality-demo/README.md) 包含五个部门的职责、接口约定、交接日志和测试，可直接运行，无需重新初始化。看板可修改项目文件，请仅在本机使用。

## 为什么做这个项目？

用 AI 开发稍大一点的项目时，最常见的 3 个痛点：
1. **上下文爆炸**：修一个小按钮，Agent 却读了一堆无关模块的代码。
2. **新开对话就失忆**：老对话太长变笨，新开对话又忘了上次踩过的坑。
3. **边界漂移**：新需求悄悄改坏了别的模块，多 Agent 并发开发时互相踩文件。

项目通过 [部门账本](examples/PROJECT_MODULES.example.json) 记录文件归属。新会话可以先读目标部门的边界卡和最近五条日志，再查看需要修改的代码。`check_boundaries` 检查指定目录中的文件归属，传入 `deptId` 时还会检查 Git 工作区中的越界改动。

---

## 完整文档导航

- [01 · 这个工具能干什么？底层是如何做到的（省上下文 / 防污染 / 边界门禁）](./docs/01-overview-and-principles.md)
- [02 · 插件工作流可视化（架构思维导图、三档分诊流程图、Swarm 协作时序图）](./docs/02-workflow-visualization.md)
- [03 · 端到端实战案例（探测项目 → 划分部门 → 跨部门拆单与 QA 验收）](./docs/03-walkthrough-example.md)
- [04 · Antigravity 与 OpenCode 详细使用指南（保姆级 + 排错 FAQ）](./docs/04-usage-guide-antigravity-opencode.md)
- [Codex 项目配置与多 Agent 协作练习](examples/gps-quality-demo/README.md)

下载仓库后，可用浏览器直接打开 [工作流全景图](docs/02-workflow-visualization.html) 和 [TaskFlow 分步演示](docs/03-walkthrough-example.html)。

## 仓库结构

| 路径 | 内容 |
| --- | --- |
| [server.py](server.py) 和 [ui.html](ui.html) | MCP 服务、本地 HTTP 服务和看板页面 |
| [plugin.json](plugin.json)、[mcp_config.json](mcp_config.json) 和 [assets/](assets/) | 插件描述、启动配置和图标 |
| [skills/](skills/) | 项目初始化、单部门开发、多部门协作和部门重组流程 |
| [docs/](docs/) | 原理、使用指南和交互式演示 |
| [examples/](examples/) | 账本模板和可运行的 GPS 示例 |
| [tests/](tests/) | MCP 和 Web 服务测试 |

---

## 核心特性

- **零外部依赖**：仅需 Python 3.10+，`server.py` 单文件提供完整 MCP stdio 服务与本地 Web 服务。
- **动态建制（不绑定固定架构）**：
  - 空项目：通过 `org-bootstrap` 与你商谈定制分层与部门；
  - 存量项目：`scan_project_skeleton` 轻量扫描目录与清单，自动建议部门划分草案，确认后一键建制。
- **双模实时看板**：
  - 在 **Antigravity**（及支持 SEP-1865 MCP Apps 的客户端）里，原生嵌入右侧边栏与全局栏，1.8 秒轻量指纹实时同步状态；
  - 使用独立浏览器看板时，运行 `python server.py --web` 即可。
- **跨 Agent 规则生成**：`init_org_ledger` 可自动生成 `.agents/rules/project-architecture.md` 和通用的 `AGENTS.md`。
- **完整组织生命周期 SOP（内置 4 个 Skill）**：
  - `org-bootstrap`：冷启动建制（空项目商谈 / 存量项目扫描建议）
  - `dept-dev`：单部门上下文隔离施工 + 完工强制写日志与边界检查
  - `pmo-dispatch`：前台三档分诊 + 1 页纸 RFC 契约 + 审批门控多 Agent 并发派单与裁撤
  - `org-reorg`：部门拆分、合并、新增与文件归属重构（自动归档旧卡 + 写入 `CHANGELOG.md`）

---

## 手动安装（可选）

如果已用一句话安装，请跳过下面的配置，避免重复注册服务和技能。

### 1. Antigravity（原生插件 + 侧边栏实时看板）

将本仓库克隆或解压到 `~/.gemini/config/plugins/CyberOrg/`，确保 `plugin.json` 和 `server.py` 直接位于该目录。详见[安装指南](docs/04-usage-guide-antigravity-opencode.md)。

> macOS / Linux 用户若系统只有 `python3`，可将 `mcp_config.json` 中的 `"command": "python"` 改为 `"python3"`。

打开任意项目后，对 Agent 说：
> **「用 org-bootstrap 帮我规划这个项目的部门架构」**

### 2. Codex

参考 [TOML 配置模板](examples/gps-quality-demo/.codex/config.example.toml) 和 [示例说明](examples/gps-quality-demo/README.md)。根据项目位置修改路径，并将 [skills/](skills/) 下的四个目录复制到目标项目的 `.agents/skills/`。

### 3. 使用 mcpServers 配置的客户端

在客户端的 MCP 配置中添加：

```json
{
  "mcpServers": {
    "cyber-org": {
      "command": "python",
      "args": ["/path/to/CyberOrg/server.py"]
    }
  }
}
```

同时可以另开一个终端启动本地浏览器实时看板（与 MCP 共享同一份项目注册表与账本）：

```bash
python /path/to/CyberOrg/server.py --web --port 8765
# 浏览器打开 http://127.0.0.1:8765
```

---

## MCP 工具一览

| 工具名 | 作用 |
| :--- | :--- |
| `scan_project_skeleton` | 轻量只读扫描目录层级与清单文件，供存量项目建制建议 |
| `init_org_ledger` | 一键生成 `PROJECT_MODULES.json`、规则文件、部门边界卡、日志与 `CHANGELOG.md` |
| `open_org_board` | 打开交互式部门架构看板（Antigravity 自动弹出右侧栏） |
| `set_dept_status` | 更新部门状态（`idle` / `working` / `blocked`）、负责人与任务摘要 |
| `append_dept_log` | 向指定部门追加结构化开发/排坑日志 |
| `check_boundaries` | 扫描源码目录，检测归属冲突、未映射新文件、缺失文档与 Git 越界修改 |
| `reorg_dept` | 新增（`add`）、更新（`update`）或归档（`archive`）部门并记录架构变更史 |

---

## 运行测试

```bash
python -m unittest discover -s tests -v
```

## License

[MIT](./LICENSE)
