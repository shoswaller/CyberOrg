---
name: pmo-dispatch
description: >-
  Cross-department PMO triage, RFC contract planning, and multi-agent dispatch
  SOP. Use when evaluating whether a request needs single-dept dev, lightweight
  subagents, or full multi-department parallel execution.
---

# Triage & Cross-Department Dispatch SOP (pmo-dispatch)

## Step 1: 3-Tier Triage
Check `PROJECT_MODULES.json` and classify the request before spawning any subagents:
- **Green (Single Dept)**: 1 department, no shared schema/API changes → run `dept-dev` directly in place.
- **Yellow (2 Depts, Lightweight)**: 2 departments with clear handoff → use lightweight subagents or sequential execution.
- **Red (Full Multi-Dept / Parallel)**: >=3 departments, or shared database/protocol changes + parallel frontend/backend work → run full RFC + parallel dispatch below.

## Step 2: Contract-First RFC (Do Not Edit Business Code Here)
1. Read `PROJECT_MODULES.json`, project rules, and only the involved departments' boundary cards.
2. If new shared files or ownership shifts are introduced, declare their new owning department explicitly in the RFC.
3. Write a 1-page contract at `<docsRoot>/rfcs/YYYYMMDD-<slug>.md` (goal, schema/API contracts, staged per-department tickets).

## Step 3: Approval-Gated Parallel Dispatch (1 Specialist per Dept + 1 QA)
**Rule: Always present the proposed specialist roster and wait for explicit user approval before spawning parallel workers.**
- **Antigravity**: After user approval (and `/swarm` enabled), spawn 1 specialist per involved dept + 1 `@qa` via `swarm(action="add")` (using `workspace: "share"` for concurrent editors), and update statuses with `set_dept_status(working)`.
- **Claude Code / Other MCP Agents**: Spawn scoped subagents (or guide the user to run isolated sessions) where each worker reads only the RFC + its own department card/log + owned files.

## Step 4: QA Verification & Approval-Gated Teardown
1. After `@qa` runs tests and `check_boundaries`, merge all isolated edits back to the main working tree.
2. Confirm every involved department called `append_dept_log` and `set_dept_status(idle)`.
3. **Before terminating temporary workers** (e.g., `swarm(action="kill")`), present the QA summary and termination list to the user for explicit approval.
