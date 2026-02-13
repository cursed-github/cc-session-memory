# Session Memory — MCP Server for Claude Code

**Give Claude persistent memory across terminal sessions.**

When you're vibecoding with Claude Code and your terminal closes, all context is gone. Next session, you start from zero — re-explaining decisions, re-describing architecture, re-establishing context. This is the single biggest friction point in multi-session Claude Code workflows.

Session Memory fixes this. It's an MCP server that gives Claude 5 tools to save and restore session context. No wrapper scripts, no slash commands — just say "save session progress" or "load last session" in plain English, and Claude handles the rest.

---

## The Problem

Claude Code is stateless across terminal sessions. Every time you close your terminal and reopen it:

- Claude doesn't know what you built yesterday
- Architectural decisions need to be re-explained
- You waste the first 5-10 minutes of every session re-establishing context
- Important decisions and TODOs fall through the cracks

This gets worse the longer a project runs. By week two, you're spending more time on context recovery than actual coding.

## The Solution

Session Memory is a lightweight MCP server (single Python file, one dependency) that stores session data per-project in a `.claude-sessions/` directory. It provides 5 tools:

| Tool                    | What it does                                                  |
| ----------------------- | ------------------------------------------------------------- |
| `save_note`             | Capture a quick note mid-session (decisions, TODOs, blockers) |
| `save_session_summary`  | Write a full end-of-session summary, folding in all notes     |
| `load_previous_session` | Restore context from the last session + any orphaned notes    |
| `get_current_notes`     | Review everything captured so far this session                |
| `delete_session_data`   | Clean up all session files for a project                      |

The key design choice: **everything is natural language.** Users don't learn commands or remember syntax. They just talk to Claude the way they normally would.

## How It Works

```
Session 1                          Session 2
┌─────────────────────┐            ┌─────────────────────┐
│ "save a note that   │            │ "load last session"  │
│  we're using        │            │                     │
│  Postgres"          │            │  → Claude loads     │
│                     │            │    summary + notes  │
│  → current.jsonl    │            │    and has full     │
│                     │            │    context          │
│ "save session       │            │                     │
│  progress"          │            │ "what were the      │
│                     │            │  blockers?"         │
│  → session-2024-    │            │                     │
│    01-15T....md     │            │  → reads from       │
│    (notes folded    │            │    summary          │
│     in, jsonl       │            │                     │
│     cleared)        │            │                     │
└─────────────────────┘            └─────────────────────┘
```

**Storage format:**

- Notes are appended to `current.jsonl` as you work (one JSON object per line)
- Session summaries are written as timestamped Markdown files (human-readable, git-friendly)
- Loading a session reads the latest `.md` + any orphaned `current.jsonl` notes from a crashed session
- All data lives in `.claude-sessions/` inside the project directory — no global state, no cross-project leakage

## Quick Start

### 1. Install

```bash
pip install mcp
git clone https://github.com/YOUR_USERNAME/session-memory.git
```

### 2. Register the MCP server

Add to your Claude Code project config (`.claude.json` under `mcpServers`):

```json
{
  "session-memory": {
    "command": "python",
    "args": ["/absolute/path/to/session-memory/server.py"],
    "env": {
      "PROJECT_DIR": "${CLAUDE_PROJECT_DIR}"
    }
  }
}
```

`${CLAUDE_PROJECT_DIR}` is a Claude Code variable that resolves to the current project directory at runtime, so session data is always scoped to the right project.

### 3. Add CLAUDE.md instructions (recommended)

Copy the contents of [`example-claude-md.md`](example-claude-md.md) into your project's `CLAUDE.md`. This tells Claude _when_ to use the tools proactively (e.g., auto-loading context at session start).

### 4. Add to .gitignore

```
.claude-sessions/
```

### 5. Use it

Just talk to Claude:

```
You: save a note that we decided to use Postgres instead of SQLite
Claude: Note saved [decision]: we decided to use Postgres instead of SQLite

You: save session progress
Claude: [writes summary with accomplishments, decisions, blockers, next steps]

--- next day, new terminal ---

You: load last session
Claude: [restores full context from previous session]
```

## Design Decisions

**Why MCP and not a wrapper script?**
MCP is the standard protocol for extending Claude's capabilities. It works across Claude Code, Claude Desktop, and any MCP-compatible client. A wrapper script would be fragile, non-portable, and fight against the tool's architecture rather than working with it.

**Why per-project storage?**
Session context is project-specific. Decisions about your web app's database have nothing to do with your CLI tool's argument parser. Storing data in `.claude-sessions/` inside each project keeps context scoped and makes cleanup trivial.

**Why JSONL for notes and Markdown for summaries?**
Notes need to be append-friendly (no file parsing on every write) — JSONL is perfect for this. Summaries are written once and read by both Claude and humans — Markdown is the natural choice. Summaries are also diffable and reviewable if you ever want to commit them.

**Why natural language over slash commands?**
The whole point of an AI coding assistant is that you communicate in natural language. Adding `/save-session` commands creates a parallel interface that users have to discover and remember. "Save session progress" is self-documenting.

**Why 5 tools and not 1 or 2?**
Each tool maps to a distinct user intent with different inputs and outputs. Collapsing them would force Claude to infer intent from ambiguous parameters. Splitting further would add complexity without value. Five is the right number.

## Technical Details

- **Runtime:** Python 3.10+
- **Dependencies:** `mcp` (the official MCP Python SDK)
- **Architecture:** Single-file MCP server (`server.py`, ~120 lines)
- **Transport:** stdio (standard for Claude Code MCP servers)
- **Storage:** Local filesystem, no database, no network calls
- **Timestamps:** UTC ISO 8601 throughout

## Project Structure

```
session-memory/
├── server.py              # The MCP server (all 5 tools)
├── pyproject.toml         # Project metadata
├── example-claude-md.md   # CLAUDE.md block for per-project setup
└── README.md
```

## License

MIT
