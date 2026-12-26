# CyberOrg v1.3.0 · 一句话安装

在 **WorkBuddy、豆包工作、Codex 或 Claude Code** 的本地会话中，发送下面这一句即可开始。

> 请为我安装 CyberOrg，按照 https://raw.githubusercontent.com/shoswaller/CyberOrg/main/install.md 操作，只配置当前客户端，完成后帮我验证连接。

也可以把 [GitHub 仓库](https://github.com/shoswaller/CyberOrg) 发给助手，请它先读根目录的 `install.md`。普通用户无需手动改配置。请核对来自官方仓库的下载和客户端授权提示。豆包工作需要在应用内保存连接器，助手会准备填写页。详细步骤见[四端说明与验证方法](docs/clients.md)。

## 给执行安装的助手

先确认用户要求的是安装、验证、修复、升级还是卸载。只处理当前用户选中的客户端。请在**用户实际使用该客户端的电脑**执行，避免把程序装到临时云电脑、网页沙箱或远程开发容器。当前对话无法操作本机时，直接说明并给出切换本地会话的最短步骤。

### 1. 选择目标

根据当前客户端和用户的要求选择一个参数。开发工具和办公工具可能装在同一台电脑上，无法判断时只问一次「想装到哪个应用？」。无需用户提供 Python 路径或配置文件位置。

| 当前应用 | 安装参数 | 安装器会做什么 |
| --- | --- | --- |
| WorkBuddy 桌面端 | `--client workbuddy` | 合并用户 MCP 配置，放置 4 个技能 |
| 豆包工作电脑版 | `--client doubao` | 安装服务，准备本地填写助手和 4 个技能包，继续执行第 3 步 |
| Codex | `--client codex` | 合并用户 TOML 配置，放置 4 个技能 |
| Claude Code | `--client claude` | 合并用户 JSON 配置，放置 4 个技能 |

默认仅安装在用户目录。安装记录和程序位于 `~/.cyber-org/clients/<客户端标识>/`。不需要管理员权限，不要改动业务项目、创建账本、覆盖同名服务或导出个人配置。配置备份只保存在本机，可能含私密数据。不要把配置、备份或环境变量发给外部服务。

### 2. 下载并运行

只使用 [shoswaller/CyberOrg 的 v1.3.0 发行版](https://github.com/shoswaller/CyberOrg/releases/tag/v1.3.0)。在新建的本机临时目录中操作。以下命令以 WorkBuddy 为例，**把 workbuddy 换成第 1 步选择的标识**。不能启动本机程序时，不要声称已安装。

**方式 A · 电脑已有可长期使用的 Python 3.10+**

下载 [v1.3.0 完整源码 ZIP](https://github.com/shoswaller/CyberOrg/archive/refs/tags/v1.3.0.zip) 并解压，或使用下列固定版本的 Git 命令。只需选一种。先确认下载来源和版本，进入包含 `install.py`、`installer/`、`server.py`、`skills/` 的完整目录。

```sh
git clone --depth 1 --branch v1.3.0 https://github.com/shoswaller/CyberOrg.git
cd CyberOrg
python -B install.py install --client workbuddy
```

根据本机环境可改用 `python3` 或 `py -3`。不要使用即将被清理的虚拟环境。已有 Codex 配置需 Python 3.11+ 才能安全合并，旧环境请使用方式 B。运行时无需 pip 安装任何第三方库。

**方式 B · 没有可用 Python 或希望使用独立程序**

按系统只取对应启动器，下载到空目录，检查来源和内容后再运行。启动器会下载同版本程序包与 `SHA256SUMS`，校验后解压并调用安装程序。核对失败立即停止。无需安装 Git、Python 或修改系统脚本策略。

Windows x64，使用 [install.ps1](https://raw.githubusercontent.com/shoswaller/CyberOrg/v1.3.0/install.ps1)。

```powershell
Invoke-WebRequest -UseBasicParsing -Uri 'https://raw.githubusercontent.com/shoswaller/CyberOrg/v1.3.0/install.ps1' -OutFile .\install.ps1
.\install.ps1 install --client workbuddy
```

macOS Apple Silicon / Intel、Linux x64，使用 [install.sh](https://raw.githubusercontent.com/shoswaller/CyberOrg/v1.3.0/install.sh)。

```sh
curl -fsSL --proto '=https' --proto-redir '=https' https://raw.githubusercontent.com/shoswaller/CyberOrg/v1.3.0/install.sh -o install.sh
sh install.sh install --client workbuddy
```

脚本被系统策略拦截时，改用方式 A。也可以直接从同一发布页下载当前平台 ZIP 和校验清单，逐项核对 SHA256 后在独立目录完整解压，运行其中的 `cyber-org.exe install --client workbuddy` 或 `./cyber-org install --client workbuddy`。保留系统安全设置。若发行包尚未发布或架构不支持，使用方式 A。不要从第三方镜像下载替代可执行程序。

### 3. 在客户端启用

检查退出码及输出。成功自检应包含 `version` 为 `1.3.0`、7 个主要工具、`checked_files` 为 1。自检使用临时项目，不接触用户业务文件。

- **configured** 表示配置已经写入且本地服务通过自检。让客户端重新加载工具，必要时提示用户新建会话或重启一次。WorkBuddy 若未显示服务，按[客户端指南](docs/clients.md)检查本地连接器。不要反复新增同名服务。
- **needs_setup** 表示豆包工作还需完成界面操作。打开输出中 `guide` 指向的本地 `index.html`。在「插件·技能·伙伴 → 插件 → 添加 → 新建自定义连接器」选择 STDIO，按 `connector` 的 name、command、args 分别填写，环境变量留空。在客户端允许且获得用户授权时协助填写，保留必要的信任和保存确认。按需从同目录的 `skills/` 或四个 ZIP 导入技能。不要改写应用私有数据库。
- **error** 或非零退出码表示未完成。检查错误指出的路径、同名配置、文件占用或运行环境。保留已有配置和用户修改，不能通过删除整个配置文件或关闭安全保护解决冲突。优先用相同版本重新检查，报告仍缺的步骤。

### 4. 验证与交付

实际在客户端调用 `cyber_org` 的 `scan_project_skeleton`，传入专为验收创建的空临时目录绝对路径作为 `projectPath`。确认返回的目录正确且 `isEmpty=true`。验证后只清理本次创建的临时目录。确认 4 个技能是否可以使用。

向用户报告版本、装到了哪个应用、**本地服务自检结果和客户端连接结果**。若当前会话尚未重新载入工具，明确说明「本机服务已就绪，应用内连接待确认」，提供下一步，不把本地自检当作已连接。连接验证后用户可说「请用 CyberOrg 帮我规划当前工作文件夹的分工，先给方案」。

## 已安装时怎么办

使用同一下载方式，把命令中的 `install` 动作替换成下表对应动作，保持 `--client` 不变。不要用安装目录中的运行时替换它自身。重复安装会检查已有记录，遇到已被修改的托管文件会停止。保留项目账本、日志和业务文件。

| 目标 | 动作 |
| --- | --- |
| 只检查配置、文件及本机服务 | `verify` |
| 补齐丢失的托管文件或注册项 | `repair` |
| 更新到下载的版本 | [`upgrade`](upgrade.md) |
| 移除指定客户端的托管安装 | [`uninstall`](uninstall.md) |
| 查看目标和冲突，不写入文件 | `install --dry-run` |

需要隔离测试时，可附加 `--home <空临时目录>`。它会覆盖用户目录选择并忽略客户端配置目录环境变量，仅用于测试。正式安装不要传入。
