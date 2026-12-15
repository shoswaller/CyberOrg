# 项目研发部门制度（CyberOrg）

从本文件所在目录读取 `PROJECT_MODULES.json`。主 Agent 调用 `open_org_board`，每次给工具显式传入这个目录的绝对路径作为 `projectPath`，核实返回项目名为“GPS 采样质量报告”。工具不可用时说明情况，可以继续只读分析，不要声称已完成工具操作。

- **部门账本**：所有部门职责与文件归属以 `PROJECT_MODULES.json` 为唯一真相源。
- **前台分诊**：单部门小需求直接走 `dept-dev`；2 部门小联调走轻量 Subagent；≥3 个部门或改公共契约走 `pmo-dispatch`。
- **审批门控**：在并发多 Agent 模式下，拉起（add）与裁撤（kill）临时专员前须先征得用户同意。
- **单部门开发**：只读取目标部门边界卡与排坑日志，严禁越界修改其他部门文件。
- **完工收尾**：必须调用 `check_boundaries` 校验边界并调用 `append_dept_log` 写入开发/Debug 日志。

## 本项目的 Codex 协作约定

- 主 Agent 承担 PMO。多部门需求先在 `docs/rfcs/` 约定输入、输出、异常和验收样本。每个子 Agent 只改分给它的文件。子 Agent 读本部门卡、最近五条日志及本次 RFC，汇报实际改动、决策和测试结果。
- 多个子 Agent 共享工作区时，主 Agent 串行调用状态和日志工具，代各部门落盘，避免并发覆盖。状态只用 `status` 和 `owner`，避免用临时任务覆盖 `summary` 中的长期职责。独立开发时由当前 Agent 执行。
- 验收运行 `python -B -m unittest discover -s tests -v` 和 `python -B -m gps_report data/track.csv --format json`。全局检查还要核实扫描范围、数量和 `missingPaths`。仅在干净且独立的 Git 工作区将带 `deptId` 的检查用作越界证据。共享区核对每人的文件清单和实际差异。
- 通过后逐部门记录验证命令与结果并恢复 `idle`，清空 `owner`。失败时记录原因及未完成项，设为 `blocked` 并分派修复。新增文件须同步账本和部门卡。不要用覆盖初始化的方式修复归属。
