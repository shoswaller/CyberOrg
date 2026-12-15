# 质量判定

- **部门 ID**：`quality`
- **所属层级**：数据处理
- **核心职责**：按样本分类，统计数量和良好样本占比。

## 对外暴露契约（exposes）
- classify(row)
- summarize(rows) → dict

## 依赖上游（consumes）
- CSV 行结构

## 归属文件清单（仅可修改以下范围）
- `gps_report/quality.py`

## 注意事项
- 严禁越界修改其他部门文件；若需求触发跨部门共享能力，须先走 `pmo-dispatch` 或 `org-reorg`。
