---
name: dept-dev
description: >-
  Single-department context-isolated development SOP. Use when developing,
  fixing a bug, or refactoring within one specific department listed in
  PROJECT_MODULES.json without loading unrelated codebase context.
---

# Single-Department Development SOP (dept-dev)

## 1. Before Editing (Context Isolation)
1. Call `open_org_board(projectPath="<project_root>")` to sync the org board and confirm the current project.
2. Read `PROJECT_MODULES.json` to locate the target department's `docPath` and `logPath` (do not read other departments' source code).
3. Read only the target department's **boundary card** and **recent log entries (last 5)**.
4. Call `set_dept_status(deptId="<id>", status="working", owner="<short_task>", projectPath=...)`.

## 2. During Development (Boundary Guard)
- Edit **only** files listed in this department's `files` scope.
- **If a requirement causes boundary drift** (e.g., a new component must be shared across two departments):
  - **Stop and inform the user**: decide whether to extract the shared capability into a Platform/Infra department or run `pmo-dispatch` / `org-reorg` to update ownership.

## 3. Wrap-Up & Handoff
1. Run relevant unit tests / type checks / build checks.
2. Call `check_boundaries(deptId="<id>", projectPath=...)` to verify zero overlaps, zero unmapped files, and zero out-of-scope git changes.
3. Call `append_dept_log` with changes, pitfalls/decisions, and verification results.
4. Call `set_dept_status(deptId="<id>", status="idle", owner="", summary="<one-line outcome>", projectPath=...)`.
