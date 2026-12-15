---
name: org-reorg
description: >-
  Organization restructuring SOP (split, merge, add, or reassign file ownership)
  for any project using PROJECT_MODULES.json.
---

# Organization Restructuring SOP (org-reorg)

Use this workflow when splitting, merging, adding departments, or changing file ownership rules:

1. **Freeze Active Work**: Verify none of the affected departments have `status == "working"` in `PROJECT_MODULES.json`.
2. **Enforce Single Ownership**: Every source file may belong to **at most one** department. If a capability becomes shared across business departments, extract it into a Platform/Infra department instead of dual-owning it.
3. **Make New Contracts Explicit**: When splitting a department, document former internal calls as explicit `exposes` / `consumes` contracts between the new departments.
4. **Preserve History & Archive**: Migrate key pitfalls/decisions from old boundary cards/logs into the new ones, then call `reorg_dept` (`add` / `update` / `archive`) so `PROJECT_MODULES.json`, `_archive/`, and `CHANGELOG.md` stay in sync.
5. **Mandatory Boundary Check**: Call `check_boundaries(projectPath=...)` and confirm **0 conflicts, 0 unmapped files, 0 missing docs**.
