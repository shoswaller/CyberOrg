---
name: org-reorg
description: >-
  在已启用 CyberOrg 的项目中调整分工，例如“拆分设计组”“合并两个部门”或“把预算表交给财务组”。
  Add, split, merge or reassign file ownership only in a CyberOrg project with PROJECT_MODULES.json. Skip general organization advice.
---

# CyberOrg 调整分工 · Reorganize departments

可直接说「用 CyberOrg 把预算表从项目组移交给财务组」。先核对是否有人正在修改文件，再列出交接前后的负责人。保留原有经验和记录，调整后逐项检查是否有遗漏。

Use the user's language. 先说明哪些文件由谁接手、原来的记录保留在哪里。Pass the selected project's absolute `projectPath` on every CyberOrg call. If required tools or the ledger are unavailable, explain the limitation and provide a proposal only. Never reinitialize to change ownership.

## 拟定交接方案 · Prepare

1. Read `PROJECT_MODULES.json` and call `open_org_board`. Review affected cards, recent logs and current file assignments. If an affected department is `working`, coordinate a handoff before changing its ownership. Never force another worker to idle.
2. Map old and new ownership. Assign each scanned file once. Shared components or templates need one maintainer and explicit `exposes` and `consumes` agreements for other users. Record these when splitting departments.
3. Show the proposed transfers, new roles and archives. Stop for planning-only requests. Confirm any changes beyond the user's authorization before applying them.

## 执行并核验 · Apply and verify

- Save key decisions and lessons from old cards and logs before moving ownership. Avoid reusing an archived ID if this would overwrite its log or card.
- Call `reorg_dept` serially with `deptId` and a clear `reason`. Use `action="add"` with a unique ID, `name` and responsibilities. For `action="update"`, include the **complete** replacement `files` list when changing ownership. Transfer files before `action="archive"`. An archive moves the old card to `<docsRoot>/departments/_archive/` and leaves the log in place.
- Synchronize each affected active Markdown card with the ledger. Check `<docsRoot>/departments/CHANGELOG.md` and the archived cards. If a step fails, report the applied and outstanding changes before proceeding.
- Run global `check_boundaries`. Verify `scannedCount` covers the expected files and inspect `conflicts`, `unmapped`, `missingDocs` and `missingPaths`, even when `ok` is true. Report any gaps. Use `append_dept_log` for the receiving departments with `deptId`, `logType="reorg"`, `changes`, `pitfall` and actual `verified` evidence.
