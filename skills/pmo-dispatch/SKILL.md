---
name: pmo-dispatch
description: >-
  仅用于已启用 CyberOrg 的项目，按部门拆解需求、约定交付和验收，例如“让调研、预算和文档组一起完成方案”。
  Coordinate project departments and parallel agents only for CyberOrg work with PROJECT_MODULES.json. Skip ordinary planning.
---

# CyberOrg 跨部门协作 · Coordinate a project

可直接说「用 CyberOrg 让调研组整理资料，写作组出报告，审核组核对数字」。先列出分工和验收方法，得到同意后再启动临时成员。若只能由一个助手按顺序工作，请提前说清楚。验收后列出临时成员，等用户确认再结束协作。

Use the user's language. 用日常用语讲清每个人负责什么，哪些任务需要先完成，最后交付哪些文件。Pass the selected project's absolute `projectPath` on every CyberOrg call. If the ledger or necessary tools are missing, name the gap, offer a plan and stop before dispatch or writes. Never auto-initialize.

## 分工 · Choose the workflow

Read `PROJECT_MODULES.json`, project rules and the relevant department cards. Call `open_org_board` to verify the project, statuses and owners.

- **Green** — One department, no shared agreement changes. Use `dept-dev`.
- **Yellow** — Two departments, straightforward handoff. Work sequentially or use approved lightweight subagents.
- **Red** — Three or more departments, or a shared format, API, protocol or database change. Draft a one-page agreement (RFC) with goals, inputs, outputs, staged assignments, owners for new files and acceptance criteria. For example, agree which spreadsheet columns the report will use before either team edits files.
- For a plan-only request, present the plan in chat and stop. For approved project documentation, save the agreement at `<docsRoot>/rfcs/YYYYMMDD-<slug>.md`. Keep business files unchanged during planning.

## 执行 · Coordinate workers

1. Show the proposed roster, including responsibility for quality checks. **Obtain explicit approval before starting temporary workers** unless already granted for this roster. Use one specialist per involved department and a reviewer for full parallel work.
2. Use available host capabilities such as scoped subagents, a WorkBuddy expert team or 豆包工作 partners. On Antigravity use `swarm(action="add")` only when available and authorized. If parallel execution is unavailable, label the fallback “单个助手按顺序执行” (sequential work by one assistant). If the user requires real parallel workers, report the limitation instead of simulating them.
3. Give each worker the agreement, its own card, five recent log entries and owned files. Respect dependencies and assign each output once. The coordinator alone updates the shared ledger and logs, one call at a time. Set `set_dept_status` with `deptId`, `status="working"` and `owner`. Leave `summary` unchanged. Status is not a file lock.

## 验收与交接 · Review and hand off

- Review actual changes against assignments. Integrate approved isolated outputs and check the combined result against the agreement. Run relevant tests or inspect the final documents. Return failures to their owners for correction.
- Run global `check_boundaries`. Verify `scannedCount`, `missingPaths`, `missingDocs`, `unmapped` and `conflicts`. A per-department Git check in a shared workspace cannot identify who made each edit.
- For each participating department, call `append_dept_log` with `deptId`, `changes`, `pitfall` and actual `verified` results, including skipped checks. Use `set_dept_status` to mark completed work `idle` with `owner=""`, or unresolved work `blocked`.
- Present deliverables, evidence, open issues and the list of temporary workers to close. **Obtain explicit approval before closing temporary workers**, including `swarm(action="kill")` where supported.
