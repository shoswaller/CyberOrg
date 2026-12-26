---
name: dept-dev
description: >-
  在已启用 CyberOrg 的项目内处理单个部门的任务，例如“只修复读取模块”或“只更新预算组负责的表格”。
  Use for one department's work, fixes or refactors in a CyberOrg project with PROJECT_MODULES.json. Skip unrelated edits.
---

# CyberOrg 单部门工作 · Work within one department

可直接说「用 CyberOrg 让预算组复核这份报价表，保留原有公式」。先核对谁负责这份文件，遇到其他组负责的内容就说明需要谁配合。完成时给出文件位置、核验结果和未解决的问题。

Use the user's language. 先告诉用户将处理哪个部门、哪些文件以及如何检查结果。Use the selected project root's absolute path as `projectPath` on every tool call. If the ledger or required CyberOrg tools are missing, explain what is unavailable. Do not initialize automatically or report unperformed checks.

## 开始前 · Confirm scope

1. Read `PROJECT_MODULES.json` and call `open_org_board`. Confirm the project, department ID and current owner. Avoid taking over another worker's active assignment.
2. Read that department's `docPath`, the five most recent entries at `logPath`, relevant agreements and the files needed for this task. Avoid unrelated implementations. Record pre-existing edits where possible.
3. For read-only requests, stop after the requested analysis. For authorized edits, call `set_dept_status` with `deptId`, `status="working"` and `owner`. Omit `summary` to preserve the department's long-term role. When a coordinator manages status and logs, report back to that coordinator for all writes.

## 执行与交接 · Deliver and verify

- Edit only paths owned by this department's `files`. If another department or a shared interface must change, pause and propose `pmo-dispatch` or `org-reorg`. Status does not lock files.
- Check the deliverable against the request. Run relevant tests, type or build checks for code. 对表格或文档，可核对合计、关键字段和交付格式。
- Call `check_boundaries` with the department's `deptId`. Review `scannedCount`, `conflicts`, `unmapped`, `missingDocs`, `missingPaths` and `dirtyOutsideDept`. A shared Git workspace shows everyone's changes. Compare actual edits with the starting state. Do not infer authorship or Git coverage from an empty list.
- Call `append_dept_log` with `deptId`, `changes`, `pitfall` and explicit `verified` evidence, including any failed or skipped checks. Use `set_dept_status` to mark accepted work `idle` with `owner=""`, or `blocked` if unresolved. Report the output path, actual results and remaining issues.
