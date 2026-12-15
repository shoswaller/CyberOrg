# 数据读取

- **部门 ID**：`ingest`
- **所属层级**：数据处理
- **核心职责**：读取 CSV，检查表头，保留每个样本的原始字段。

## 对外暴露契约（exposes）
- read_rows(path) → 可迭代字典行

## 依赖上游（consumes）
- （无外部依赖）

## 归属文件清单（仅可修改以下范围）
- `gps_report/reader.py`

## 注意事项
- 严禁越界修改其他部门文件；若需求触发跨部门共享能力，须先走 `pmo-dispatch` 或 `org-reorg`。
