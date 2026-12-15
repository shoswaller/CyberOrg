# 测试验收

- **部门 ID**：`qa`
- **所属层级**：统筹与验收
- **核心职责**：维护合成样本及单元、集成测试。

## 对外暴露契约（exposes）
- unittest 验收结果

## 依赖上游（consumes）
- 第一版 RFC 和三个模块接口

## 归属文件清单（仅可修改以下范围）
- `tests/test_report.py`
- `data/track.csv`

## 注意事项
- 严禁越界修改其他部门文件；若需求触发跨部门共享能力，须先走 `pmo-dispatch` 或 `org-reorg`。
