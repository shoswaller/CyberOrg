---
name: org-bootstrap
description: >-
  仅在用户明确要求用 CyberOrg 规划项目分工或建立部门账本时使用，例如“帮我用 CyberOrg 给这个文件夹分工”。
  Plan a new or existing project's departments only on a CyberOrg setup request. Skip installation, connection tests and ordinary folder work.
---

# CyberOrg 项目分工 · Plan project ownership

可直接说「用 CyberOrg 把这批资料分给调研组和写作组，先给我一张分工表」。先看用户选中的文件夹，说明每组要交什么、交给谁。等用户确认方案后再建账。缺少连接器时，说明还需启用哪个工具。

Use the user's language. 对普通用户，先用“谁负责哪些文件、交给谁、怎么验收”解释方案。Only act on the folder the user selected. Pass its absolute path as `projectPath` on every MCP call. If a tool or folder is unavailable, name the missing access and offer a draft only. Never claim the project was scanned or initialized without tool results.

## 先看目录，再拟方案 · Read-only planning

1. Call `scan_project_skeleton`. If `alreadyInitialized`, open `open_org_board`, summarize the current division of work and use `org-reorg` for requested changes. Do not reinitialize.
2. If `isEmpty`, ask only for missing essentials, such as the desired output, tools or technology, and which parts need separate owners. For existing projects use the returned directory list, relevant manifests and entry points. Avoid reading all code or documents.
3. Propose a small table of responsibilities, folders, inputs and deliverables. Map these to `layers`, non-overlapping `scanRoots` and `departments` with `id`, `name`, `layer`, `summary`, `files`, `exposes` and `consumes`. Use project-relative paths and a single owner per file. Include relevant test or review folders.
4. Explain which files would be written and check for existing department cards and change logs. **Wait for approval of this plan.** 只要求规划时，到此为止，不创建任何文件。

## 确认后建账 · Initialize and verify

- After approval call `init_org_ledger` with the agreed fields and `projectPath`. Use `targetAgents=["generic"]` for general clients or include `"antigravity"` for its rules. Preserve existing instructions and documents. Do not pass `overwrite=true`.
- Run `check_boundaries`, then `open_org_board`. Check `scannedCount` against the agreed folders, inspect `conflicts`, `unmapped`, `missingDocs` and `missingPaths` even if `ok` is true. Resolve ownership issues within the approved scope. Report empty or skipped folders and outstanding problems.
- Tell the user where to find `PROJECT_MODULES.json`, department cards and logs, and how to start the first task. 区分“已建立分工”和“已检查实际文件”。空目录尚无文件可验收。
