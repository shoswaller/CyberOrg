# 用 Codex 和 CyberOrg 开发 GPS 采样报告

这个示例包含一份能运行的第一版、五个部门和一次协作记录。无需重新初始化账本，运行第一版后即可尝试第二版需求。示例用合成数据和练习阈值，不用于评估真实设备定位性能。

## 1. 先复现第一版

从 CyberOrg 仓库根目录运行以下命令。业务代码只用 Python 3.10+ 标准库。

```powershell
cd examples/gps-quality-demo
python -B -m gps_report data/track.csv
python -B -m gps_report data/track.csv --format json
python -B -m unittest discover -s tests -v
```

预期文本为 `total=8 good=4 weak=2 invalid=2 good_rate_pct=50.00`，8 项测试通过。良好率分母包含无效行。阈值、异常处理和返回格式详见 [第一版 RFC](docs/rfcs/20261214-track-quality.md)。

## 2. 连接本地 Codex

从示例目录 `examples/gps-quality-demo/` 完成以下配置。仅运行统计工具和测试时可以跳过本节。

1. 将 [配置模板](.codex/config.example.toml) 复制为 `.codex/config.toml`。如果已有该文件，手动合并服务配置。把模板中的 `/path/to/CyberOrg` 换成仓库根目录的绝对路径，按需设置 Python 解释器。Windows 路径可用正斜杠。
2. 将仓库 [skills/](../../skills/) 下四个目录复制到示例的 `.agents/skills/`。本机配置、Skill 副本和运行时注册表都由 Git 忽略。
3. 在 Codex 中打开示例目录，或在该目录运行 `codex`。检查本地配置和脚本后再决定是否信任项目。使用同一路径打开和验证，避免在 Windows 上混用盘符与 UNC 路径。

在同一目录的 PowerShell 中执行 `codex mcp get cyber_org`，应能看到 stdio、Python 命令和 7 个工具。若提示找不到服务，请检查是否打开了本项目根目录、信任的路径是否与启动路径一致，尤其注意 Z 盘和 UNC 路径。CLI 交互会话用 `/mcp` 检查工具，用 `/skills` 检查技能。

在新会话发送以下提示，确认工具真的可以运行。

> 请读取 AGENTS.md 和 PROJECT_MODULES.json，调用 cyber_org 的 open_org_board、check_boundaries。projectPath 使用当前示例根目录的绝对路径。只报告项目名、部门、扫描数、冲突、未映射、缺失文档和 missingPaths，不修改业务代码。工具不可用时明确指出，不能以读文件冒充工具调用。

预期项目为 GPS 采样质量报告。扫描范围只含 `gps_report`、`tests` 和 `data`，共 5 个文件，5 个部门，缺失与冲突列表均为空。这里只配置到项目，未向用户全局注册服务。

## 3. 查看部门和交接记录

| 角色 | 负责范围 | 最近记录 |
|---|---|---|
| pmo | [接口与验收约定](docs/rfcs/20261214-track-quality.md)、[协作规则](AGENTS.md) | [项目总控](docs/logs/pmo.md) |
| ingest | [读取 CSV 并检查列](gps_report/reader.py) | [数据读取](docs/logs/ingest.md) |
| quality | [分级和汇总](gps_report/quality.py) | [质量判定](docs/logs/quality.md) |
| cli | [输出和错误退出](gps_report/__main__.py) | [命令行](docs/logs/cli.md) |
| qa | [合成样本](data/track.csv)、[验收测试](tests/test_report.py) | [验收情况](docs/logs/qa.md) |

本次并行开发采用一个主 Agent 和四个子 Agent。先约定 `read_rows(path)`、`classify(row)` 和 `summarize(rows)`，然后开发者各写一个文件，QA 可先依据约定写测试，等模块齐备再运行全部用例。主 Agent 通过 MCP 顺序回写每个部门的状态和验证结果。状态标记不具备文件锁功能。

在示例目录另开终端启动看板。它和 Codex 读取同一份账本。浏览器访问 [本地看板](http://127.0.0.1:8765)，按 Ctrl+C 结束服务。

```powershell
python -B ../../server.py --web --host 127.0.0.1 --port 8765 --project . --data-dir .cyber-org
```

Web 模式是独立的本地看板。给 Codex 注册服务时使用 stdio 启动参数，不带 `--web`。不要对外开放这个可写接口。仅新增源码时，请手动刷新或主动运行检查。

## 4. 在 Codex 中实操第二版

下面三段依次发送。第二版是练习题，第一版尚未实现这个选项。

**先做计划**

> 使用 $pmo-dispatch。给命令行增加 --max-hdop，默认 2.0，必须是有限非负数。保留现有文本和 JSON 格式。先写一份新的 RFC，明确 quality、cli、qa 的输入、输出、文件归属和验收条件。先展示分工，等待我确认，不改业务代码。

**确认分工后开始**

> 同意这一轮并行开发。请实际启动三个 Codex 子 Agent，quality 只改 gps_report/quality.py，cli 只改 gps_report/__main__.py，qa 只改 tests/test_report.py。各自先读 RFC、本部门卡和最近五条日志。主 Agent 独占账本写入，按顺序将出场部门标为 working。请等待子 Agent 汇报，测试失败交给原负责人返工，不要添加依赖或修改测试样本。

**验收和交接**

> 运行完整 unittest。复核默认行为不变，--max-hdop 1.0 时应为 1 良好、5 较弱、2 无效、12.50%。负数、NaN、inf 必须退出 2。核对三个文件的实际改动，运行全局 check_boundaries 并检查 scannedCount 和 missingPaths。按结果写部门日志，完成的恢复 idle 并清空 owner，未完成的标 blocked。给我测试结果和未解决事项，按项目约定在结束临时专员前征求确认。

在 CLI 用 `/subagents` 查看子线程，桌面端查看子 Agent 活动。没有真实子线程时先检查客户端可用性，要求主线程明确标注顺序执行的情况。单个部门的小改动可直接使用 `$dept-dev`。

## 5. 把方法移植到其他代码库

1. 在新项目根目录的 `.codex/config.toml` 中合并本示例的 `[mcp_servers.cyber_org]` 段，修改解释器、服务、目标项目和运行数据目录。保留已有配置，同名表只能定义一次。
2. 把插件 `skills` 下四个子目录复制到目标项目的 `.agents/skills/`，保留目录层次。已有同名技能时先比较内容。项目级和用户级选择一种即可。
3. 从新项目根目录启动 Codex，调用 `$org-bootstrap` 做只读扫描。确认业务目录和测试目录都纳入 scanRoots，每个受检文件都有唯一归属，排除生成物。确认方案后用 `init_org_ledger` 初始化，传入 `targetAgents=["generic"]`。已有 AGENTS.md 时需合并原规则，已有账本时使用 `$org-reorg`。
4. 只迁移流程，不复制 GPS 示例的账本、日志或注册表。已有 Git 仓库应先记录开发前的改动。共享目录中的 Git 状态来自整个工作区，无法按作者归因。需要独立验证时使用干净的独立工作区，每次传真实的项目路径。
5. 归属变更时 `reorg_dept(action="update")` 的 files 是完整替换列表。同步核对 Markdown 边界卡，再次运行全局检查与业务测试。

## 官方参考

- [Codex 的项目级配置和信任](https://learn.chatgpt.com/docs/config-file/config-basic)
- [MCP 配置](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)
- [项目级 Skills](https://learn.chatgpt.com/docs/build-skills)
- [AGENTS.md 加载规则](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
- [Codex 子 Agent](https://learn.chatgpt.com/docs/agent-configuration/subagents)

本示例与仓库内的四个 Skill 使用 [CyberOrg MIT 许可](../../LICENSE)。
