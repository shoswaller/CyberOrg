# CyberOrg — Zero-Dependency Department Architecture Engine for AI Coding Agents

English | [简体中文](./README.md)

**CyberOrg** is a **zero-dependency (Python 3.10+ stdlib only)** MCP server, MCP App, and local web board that organizes your codebase into context-isolated "departments" for AI coding agents (**Antigravity**, **Claude Code**, **Cursor**, **Codex**, **Gemini CLI**, etc.).

## Install with one prompt

Paste this into a local session of WorkBuddy, Doubao Work, Codex, or Claude Code.

~~~text
Please install CyberOrg using https://raw.githubusercontent.com/shoswaller/CyberOrg/main/install.md for the current client only, then verify the connection.
~~~

Your assistant needs access to GitHub and permission to run local commands and save settings. Review any permission prompts. **Doubao Work requires a final connector setup and skill import in the app.** The installer prepares the required fields and files. Installation leaves your project ledger untouched.

See the [installation instructions](install.md) and [client setup and verification guide](docs/clients.md) in Chinese.

## Why CyberOrg?

When scaling AI-assisted development, three problems appear fast:
1. **Context bloat**: fixing one UI bug loads unrelated backend and infra files.
2. **Session amnesia**: long chats degrade, while fresh chats forget past pitfalls.
3. **Boundary drift**: features silently edit another module's files or leave unowned files behind.

**Core principle: Persistent department docs, ephemeral agent workers.**
- Store boundaries, contracts (`exposes`/`consumes`), and dev/debug logs in the repo (`PROJECT_MODULES.json` + lightweight markdown cards).
- Start a new session with the target department's boundary card and five recent log entries.
- Run `check_boundaries` to find overlapping ownership, unmapped files and missing documentation. Pass a department ID to check for out-of-scope Git changes.

## Explore the repository

Run the [GPS sample](examples/gps-quality-demo/README.md) from the repository root with Python 3.10 or later. The sample includes a [populated ledger](examples/gps-quality-demo/PROJECT_MODULES.json), department cards, logs and tests.

```bash
python server.py --web --project examples/gps-quality-demo --data-dir examples/gps-quality-demo/.cyber-org
```

Open the [local board](http://127.0.0.1:8765) and stop it with Ctrl+C. Keep it on localhost because it can write project files.

- [Server](server.py) and [board](ui.html)
- [Workflow skills](skills/) and [ledger template](examples/PROJECT_MODULES.example.json)
- [Guides](docs/), [workflow diagram](docs/02-workflow-visualization.html) and [interactive walkthrough](docs/03-walkthrough-example.html) in Chinese. Open the HTML files locally in a browser.
- [Server tests](tests/) and [sample tests](examples/gps-quality-demo/tests/)

## Key Features

- **Zero external dependencies**: single-file Python stdlib `server.py` + self-contained `ui.html`.
- **Dynamic onboarding (`org-bootstrap`)**: negotiates custom layers/departments for empty repos, or scans directory skeletons & manifests to propose an org chart for existing codebases.
- **Dual-mode real-time board**:
  - **Antigravity / MCP Apps hosts**: renders natively in the side pane & global sidebar with 1.8s lightweight fingerprint polling.
  - **CLI / non-MCP-App hosts**: run `python server.py --web` to view the exact same real-time board in any browser.
- **Cross-agent rules**: `init_org_ledger` generates `.agents/rules/project-architecture.md` and universal `AGENTS.md`.
- **4 built-in SOP skills**: `org-bootstrap`, `dept-dev`, `pmo-dispatch`, `org-reorg`.

## Manual setup (optional)

Skip this section if you already installed CyberOrg with the prompt above to avoid duplicate services or skills.

### Antigravity (Native Plugin)

Clone or extract the repository into `~/.gemini/config/plugins/CyberOrg/`, with `plugin.json` and `server.py` directly inside that folder.

### Codex

Adapt the [sample TOML configuration](examples/gps-quality-demo/.codex/config.example.toml) to your project in `.codex/config.toml`. Copy the four directories under [skills/](skills/) into your project’s `.agents/skills/`. The host runs subagents and the MCP server manages project records.

### Clients using mcpServers

Add to your MCP config:

```json
{
  "mcpServers": {
    "cyber-org": {
      "command": "python",
      "args": ["/path/to/CyberOrg/server.py"]
    }
  }
}
```

Optional standalone live Web Board:

```bash
python /path/to/CyberOrg/server.py --web --port 8765
# Open http://127.0.0.1:8765
```

## Run Tests

```bash
python -m unittest discover -s tests -v
```

## License

[MIT](./LICENSE)
