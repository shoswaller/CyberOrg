# 在四个客户端安装和验证 CyberOrg

在你要使用的客户端中选择**本地电脑**，新建对话，发送这句话。

~~~text
请为我安装 CyberOrg，按照 https://raw.githubusercontent.com/shoswaller/CyberOrg/main/install.md 操作，只配置当前客户端，完成后帮我验证连接。
~~~

如果助手打不开上面的链接，可以改发「请为我安装 https://github.com/shoswaller/CyberOrg ，先阅读仓库根目录的 install.md」。使用只能聊天的网页或云端会话时，请切换到能运行本机程序的客户端。请核对下载来源、应用名称和要修改的位置，再批准必要的操作。

## 先确认客户端已连接

安装器自检通过，说明本机服务能运行。请按下方对应客户端的步骤启用服务，然后**新建对话**。选择一个允许助手查看的测试文件夹，发送下面这段话。

> 请实际调用 cyber_org 的 scan_project_skeleton 工具，将我选中的测试文件夹的绝对路径作为 projectPath。只报告工具返回的项目名称、文件数量和是否已有账本。不要创建或修改项目文件。如果工具不可用，请直接告诉我。

能看到工具调用和正确的文件夹信息，就说明连接可用。首次使用时返回「尚未建立账本」很正常。需要开始分工时再说「请用 org-bootstrap 为这个项目拟定分工，等我确认后再创建账本」。

## WorkBuddy

1. 在「这台电脑」模式下打开「专家·技能·连接器」中的「连接器」，查看 `cyber_org` 是否已启用。旧版本可能将此入口称为「插件」或「MCP 服务器」。
2. 打开「技能」中的「已安装」，检查是否有下方列出的四项技能。如果没有，打开安装结果中的 `import_dir` 文件夹，通过「添加技能 → 上传技能」导入缺少的 ZIP 包。
3. 如果看不到连接器，重启客户端后复查。仍不可见时，打开 `~/.cyber-org/clients/workbuddy/import/mcp.json`，它只包含本服务的设置。按官方说明在「自定义连接器」中添加这一项。不要粘贴包含其他服务和密钥的整份用户配置。

官方帮助 · [连接器](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Connector) · [配置文件](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/MCP-Guide) · [上传技能](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market)

## 豆包工作

1. 请让助手打开安装结果中的本地填写助手 `index.html`。默认位置为 `~/.cyber-org/clients/doubao/doubao/index.html`。
2. 在电脑版「插件·技能·伙伴 → 插件 → 添加 → 新建自定义连接器」中选择 **STDIO**。从填写助手中分别复制名称、运行命令和参数，保存并启用。无需为 CyberOrg 填写令牌或服务器网址。
3. 在「技能」中上传填写助手所列的四个技能目录。如果文件选择器只接受压缩包，可以使用配套的 ZIP 文件。
4. 打开新的本地工作任务，选择 `cyber_org` 插件，发送前面的验证提示。若界面仅提供 HTTP，先检查是否正在本地电脑上使用支持 STDIO 的客户端。请勿将浏览器看板地址填为 MCP 服务地址。

安装器准备本地文件，添加连接器与导入技能由你在豆包工作中确认。若以后卸载，记得同时在客户端移除手动添加的插件和技能。

官方帮助 · [创建自定义插件](https://www.doubao.com/work/docs/zh-cn/articles/705018132598-plugins) · [使用技能](https://www.doubao.com/work/docs/zh-cn/articles/081010973544)

## Codex

安装后重开本地会话。使用命令行版时，可以通过 `/mcp` 查看 `cyber_org`，通过 `/skills` 查看技能。桌面端可直接发送前面的验证提示。若当前项目已有单独配置，先检查是否与用户级配置重复。显式设置了 `CODEX_HOME` 时，配置和技能分别写入该目录下的 `config.toml` 和 `skills/`。

官方帮助 · [MCP 配置](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) · [技能](https://learn.chatgpt.com/docs/build-skills)

## Claude Code

在本机重开 Claude Code，输入 `/mcp` 查看 `cyber_org` 的连接状态。如客户端要求信任本地服务，先确认命令指向自己的 CyberOrg 安装位置。输入 `/org-bootstrap` 可以查找项目规划技能。

官方帮助 · [MCP 服务](https://code.claude.com/docs/en/mcp) · [技能](https://code.claude.com/docs/en/skills)

## 给协助安装的人

四项技能分别是 `org-bootstrap`（规划分工）、`dept-dev`（单部门开发）、`pmo-dispatch`（跨部门协作）和 `org-reorg`（调整分工）。以下为用户级默认位置，`~` 表示当前用户的个人目录。自定义配置目录以安装器实际输出为准。

| 客户端 | 源码安装参数 | 配置位置 | 技能位置 |
| --- | --- | --- | --- |
| WorkBuddy | `--client workbuddy` | `~/.workbuddy/mcp.json` | `~/.workbuddy/skills/` |
| 豆包工作 | `--client doubao` | 填写助手旁的 `connector.json`，供手动添加 | 填写助手旁的 `skills/` |
| Codex | `--client codex` | `~/.codex/config.toml` | `~/.agents/skills/` |
| Claude Code | `--client claude` | `~/.claude.json` | `~/.claude/skills/` |

从完整源码目录运行 `python -B install.py install` 并追加表中对应参数。具体安装、检查和卸载步骤见 [install.md](../install.md)。
