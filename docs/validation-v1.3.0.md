# CyberOrg 1.3.0 安装验收

以下记录区分了本机程序、客户端配置和客户端内实际连接。测试使用隔离的用户目录和临时工作文件，未使用个人账号发送模型消息。

| 客户端 | 实际检查 | 尚需在目标电脑确认 |
| --- | --- | --- |
| Codex CLI 0.144.5 | Windows 隔离配置。设置独立 `CODEX_HOME` 后，app-server 的 `skills/list` 发现 4 个已启用技能，`mcpServerStatus/list` 发现 7 个主要工具及 5 个看板工具。实际执行 `check_boundaries`，扫描 1 个文件，无异常。 | 当前项目覆盖设置、桌面端重新加载 |
| Claude Code 2.1.223 | 隔离 `CLAUDE_CONFIG_DIR`。执行 `claude mcp get cyber_org`，用户级服务状态为 Connected。 | 在新对话中按需调用对应技能 |
| WorkBuddy | 验证配置合并、单独导出的 MCP 配置和 4 个 ZIP，使用生成的命令完成本地服务自检。 | 未在桌面端确认连接。5.12.1 随附命令行入口缺少模块，不能据此判断桌面端状态。请按[指南](clients.md)检查连接器和技能。 |
| 豆包工作 | 验证真实 STDIO 服务、生成的参数、4 个技能包和技能目录。离线填写页经不同窗口宽度和模拟剪贴板权限测试。 | 需在应用里保存并验证连接器，按需导入技能。未验证已登录账号的对话调用。 |

## 复现

在仓库根目录运行 `python -B -m unittest discover -s tests -v`，然后在 `examples/gps-quality-demo` 运行同一命令。Windows Python 3.13 实测分别通过 44 项和 8 项。检查覆盖同名冲突、保留已有设置、重复安装、升级、修复、卸载、校验失败、目录并发修改、损坏记录、自检失败回滚和无 DNS 环境的看板启动。

在独立目录测试某个客户端时，可使用以下命令。替换客户端标识即可检查其他三个目标。此处的 `--home` 只供隔离测试使用，不会将服务注册到真实用户目录。

```sh
python -B install.py install --client workbuddy --home ./test-home
python -B install.py install --client workbuddy --home ./test-home
python -B install.py verify --client workbuddy --home ./test-home
python -B install.py uninstall --client workbuddy --home ./test-home
```

Windows x64 和 Ubuntu 22.04 x64（WSL）均已实际构建独立程序，并在解压后的目录中验证四种客户端配置。启动器还使用离线 ZIP 验证成功和校验失败的处理。每次安装自检会读取看板资源，在临时目录建账并检查一个样本文件。安装器通过自检只代表本机服务可用。

[发布工作流](../.github/workflows/release.yml) 在 Windows x64、Linux x64、macOS Intel 和 Apple Silicon 上运行测试，并对每个独立程序包执行四种客户端的安装、验证和卸载。各次运行与构建结果见 [GitHub Actions](https://github.com/shoswaller/CyberOrg/actions/workflows/release.yml)。
