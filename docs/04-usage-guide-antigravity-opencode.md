# 04 · Antigravity 与 OpenCode 使用指南（保姆级）

本指南涵盖 **Antigravity（原生侧边栏实时看板）**、**OpenCode（MCP + 浏览器实时看板）** 以及其他常见 MCP 客户端的完整安装与使用步骤。

> **前置条件**：电脑已安装 **Python 3.10+**（终端运行 `python --version` 或 `python3 --version` 可正常输出版本号）。无需安装任何第三方 Python 包。

---

## 一、Antigravity 使用指南（原生插件体验）

### 1. 安装插件（克隆或解压到全局插件目录）

将 `CyberOrg` 整个文件夹放到 Antigravity 的全局插件目录下：

- **Windows**：`C:\Users\<你的用户名>\.gemini\config\plugins\CyberOrg\`
- **macOS / Linux**：`~/.gemini/config/plugins/CyberOrg/`

确认目录内直接包含 `plugin.json`、`mcp_config.json`、`server.py`、`ui.html` 和 `skills/` 文件夹。

> **macOS / Linux 注意**：如果你的终端只有 `python3` 没有 `python`，打开 `mcp_config.json`，把 `"command": "python"` 改成 `"command": "python3"` 即可。

### 2. 检查插件是否生效
- Antigravity 会自动发现新插件（无需重启）；
- 你可以在左侧栏 **Plugins** 区域看到 **`CyberOrg`** 图标，点击即可全屏打开看板；
- 或者点窗口右上角展开右侧辅助栏，点击 **`+` → `CyberOrg`** 在右侧边栏打开实时看板。

### 3. 日常使用方式
1. **首次打开新项目（或已有代码的老项目）**：
   直接在对话中发送：
   > 「用 `org-bootstrap` 扫描当前项目，和我商量怎么划分部门架构。」
2. **平时单部门改代码 / 修 Bug**：
   > 「按 `dept-dev` 开发【xx部】，帮我修复……」
   Agent 会自动弹出右侧 `CyberOrg` 看板、把该部门标为 `● 开发中`、只读该部门文件、完工后自动跑边界检查并写排坑日志。
3. **跨部门大工程（配合 `/swarm`）**：
   - 主对话前台分诊判定需要全力运作后，会先写出 1 页纸 RFC 契约并给出拟拉起的专员名单；
   - 你回复 `/swarm` 并同意拉人后，各部门专员并发施工，右侧看板每 1.8 秒自动同步状态；
   - QA 验收通过后，经你同意自动 `kill` 裁撤临时专员。

---

## 二、OpenCode 使用指南（傻瓜 3 步走）

OpenCode 没有内置 MCP App 侧边栏 iframe，因此采用 **“OpenCode 调 MCP 工具 + 本地浏览器看实时看板”** 的黄金组合（两者读写同一份项目账本，完全实时同步）。

### 第 1 步：复制 4 个 Skill 到 OpenCode 全局技能目录

1. 打开 OpenCode 全局配置目录：
   - **Windows**：`C:\Users\<你的用户名>\.config\opencode\`
   - **macOS / Linux**：`~/.config/opencode/`
2. 在里面新建文件夹 `skills`（如果还没有）。
3. 把 `CyberOrg\skills\` 下的 **4 个文件夹**（`org-bootstrap`、`dept-dev`、`pmo-dispatch`、`org-reorg`）完整复制进去：
   ```text
   ~/.config/opencode/skills/
   ├── org-bootstrap/SKILL.md
   ├── dept-dev/SKILL.md
   ├── pmo-dispatch/SKILL.md
   └── org-reorg/SKILL.md
   ```

### 第 2 步：在 `opencode.json` 中注册 MCP Server

在 OpenCode 全局配置目录（`~/.config/opencode/`）里新建或编辑 **`opencode.json`**（注意 OpenCode 的根键名是 `"mcp"`，命令是数组格式）：

**Windows 示例**（假设你把插件放在 `C:\agent_plugin\CyberOrg`）：
```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "cyber-org": {
      "type": "local",
      "command": [
        "python",
        "C:\\agent_plugin\\CyberOrg\\server.py"
      ],
      "enabled": true
    }
  }
}
```

**macOS / Linux 示例**：
```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "cyber-org": {
      "type": "local",
      "command": [
        "python3",
        "/path/to/CyberOrg/server.py"
      ],
      "enabled": true
    }
  }
}
```

**验证连接**：
1. 在任意项目目录打开终端，运行 `opencode`；
2. 在输入框输入 **`/mcp`** 回车（或在终端跑 `opencode mcp list`），看到 `cyber-org` 为已连接状态即大功告成。

### 第 3 步：打开浏览器看实时部门看板（可选）

另开一个终端窗口运行：
```bash
python /path/to/CyberOrg/server.py --web --port 8765
```
然后用浏览器打开 **`http://127.0.0.1:8765`**。
- 如果尚未加载过项目，可以在页面输入框粘贴项目绝对路径点击「加载项目」；
- 一旦 OpenCode 里的 Agent 调用了 `set_dept_status`、`append_dept_log` 或 `reorg_dept`，浏览器页面会在 1.8 秒内自动刷新状态和日志。

---

## 三、其他 MCP 客户端速查（Claude Code / Cursor / Codex）

**Codex** 使用 [TOML 配置模板](../examples/gps-quality-demo/.codex/config.example.toml)，项目级 Skill 和操作步骤见 [GPS 示例](../examples/gps-quality-demo/README.md)。

支持 `mcpServers` 字段的客户端可以使用以下 stdio 配置。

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

同时，由于 `init_org_ledger` 默认会在项目根目录生成通用的 **`AGENTS.md`**，大多数现代 Coding Agent 都能直接读懂项目的部门边界与开工守则。

---

## 四、常见问题排错（FAQ）

1. **更新了插件代码，但看板还是旧行为？**
   - MCP Server 是常驻子进程：在 Antigravity 的 **MCP Servers** 设置里重启/刷新 `CyberOrg_board` 服务，并关闭重开一次 `CyberOrg` 标签页即可。
2. **下拉框里没有显示我想看的项目？**
   - 只要在该项目的对话里让 Agent 调用一次 `open_org_board(projectPath="...")` 或 `init_org_ledger`，该项目会自动登记到项目列表中（默认保存在 `~/.cyber-org/projects_registry.json` 或 Antigravity 的 `${PLUGIN_DATA}`）。
3. **边界检查报 `unmapped`（未映射新文件）或 `conflicts`（归属冲突）怎么办？**
   - 直接对 Agent 说：**「按 `org-reorg` 修复 `check_boundaries` 报出的文件归属问题」**，Agent 会帮你把新文件划归对应部门（或把多部门共享组件抽离到中台）并更新 `CHANGELOG.md`。
4. **Windows 下报找不到 `python`？**
   - 确认 Python 已加入系统 `PATH`，或在 `mcp_config.json` / `opencode.json` 里把 `"python"` 换成完整路径（例如 `"C:\\Python312\\python.exe"`）。
