---
name: org-bootstrap
description: >-
  Bootstrap a CyberOrg department architecture for a new or existing project.
  Use when opening a project without PROJECT_MODULES.json, or when the user
  asks to plan or divide project modules and departments.
---

# Project Org Bootstrap SOP (org-bootstrap)

Use this workflow whenever a project does not yet have `PROJECT_MODULES.json`. **Never force a fixed template**; tailor the org layers and departments to the actual project.

## Step 1: Lightweight Read-Only Scan
Call `scan_project_skeleton(projectPath="<project_root>")`:
- If `alreadyInitialized == true`: call `open_org_board(projectPath=...)` and ask if the user wants to restructure (route to `org-reorg`).
- If `isEmpty == true` → **Branch A (Empty Project Negotiation)**.
- If `isEmpty == false` → **Branch B (Existing Codebase Proposal)**.

## Branch A: Empty Project Negotiation
Ask the user 2–3 concise questions:
1. Project goal & expected stack (frontend/backend/CLI/scripts/etc.).
2. Preferred org style: compact (2–4 modules) vs. layered company (Control/QA + Shared Platform + Vertical Business Depts).
3. Future modules expected to evolve independently.

Draft a proposed table of `layers`, `departments`, and expected `scanRoots`/`files`, then **wait for user confirmation**.

## Branch B: Existing Codebase Proposal
1. Read only the discovered `manifests` (`README.md`, `package.json`, `pyproject.toml`, etc.) and top-level entry points — **do not read full business source files**.
2. Propose custom `layers`, `scanRoots`, and non-overlapping `departments` (`id`, `name`, `layer`, `summary`, `files`, `exposes`, `consumes`).
3. Present the proposal to the user and **wait for confirmation or adjustments**.

## Step 3: Initialize & Verify
Once confirmed:
1. Call `init_org_ledger(...)` to generate `PROJECT_MODULES.json`, agent rules (`.agents/rules/project-architecture.md` and/or `AGENTS.md`), department boundary cards, and logs.
2. Check the returned `boundaryHealth` and resolve any `conflicts` or `unmapped` files until `check_boundaries` is clean.
3. Call `open_org_board(projectPath=...)` to display the live org board.
