# 命令行报告

- **部门 ID**：`cli`
- **所属层级**：输出
- **核心职责**：提供命令行入口、文本和 JSON 输出、异常退出码。

## 对外暴露契约（exposes）
- python -m gps_report

## 依赖上游（consumes）
- ingest.read_rows
- quality.summarize

## 归属文件清单（仅可修改以下范围）
- `gps_report/__main__.py`

## 注意事项
- 严禁越界修改其他部门文件；若需求触发跨部门共享能力，须先走 `pmo-dispatch` 或 `org-reorg`。
