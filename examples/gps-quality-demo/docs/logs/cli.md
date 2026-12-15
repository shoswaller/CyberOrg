# 命令行报告 · 开发与排坑日志

## 2026-12-14 | init | 建制初始化
- **改动**：完成 `cli` 部门边界卡初始化。
- **排坑/决策**：示例按第一版 RFC 划分职责，用合成数据演练协作。
- **验证**：由 `init_org_ledger` 初始化。

## 2026-12-14 | feature | 文本、JSON、退出码
- **改动**：支持 --format text 和 --format json。
- **排坑/决策**：输入错误写入 stderr，退出码为 2。
- **验证**：python -B -m unittest discover -s tests -v。使用 data/track.csv 两种格式均得到 8 条中 4 良好、2 较弱、2 无效。
