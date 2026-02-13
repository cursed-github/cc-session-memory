"""Session Memory MCP Server — persistent memory across Claude Code sessions."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("session-memory")


def get_sessions_dir() -> Path:
    """Return the .claude-sessions/ directory for the current project, creating it if needed."""
    base = os.environ.get("PROJECT_DIR", os.getcwd())
    sessions_dir = Path(base) / ".claude-sessions"
    sessions_dir.mkdir(parents=True, exist_ok=True)
    return sessions_dir


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@mcp.tool()
def save_note(content: str, category: str = "general") -> str:
    """Save a quick note to the current session. Use this throughout a coding session
    to capture decisions, progress, TODOs, or anything worth remembering later.

    Args:
        content: The note text to save.
        category: A short label like 'decision', 'todo', 'progress', 'blocker', or 'general'.
    """
    sessions_dir = get_sessions_dir()
    note = {
        "timestamp": _now_iso(),
        "category": category,
        "content": content,
    }
    current_file = sessions_dir / "current.jsonl"
    with current_file.open("a") as f:
        f.write(json.dumps(note) + "\n")
    return f"Note saved [{category}]: {content}"


@mcp.tool()
def save_session_summary(
    accomplished: str,
    decisions: str = "",
    blockers: str = "",
    next_steps: str = "",
) -> str:
    """Save a full session summary. Call this when wrapping up a coding session.
    Any notes saved with save_note during the session are automatically folded in.

    Args:
        accomplished: What was accomplished this session.
        decisions: Key decisions or architectural choices made.
        blockers: Anything currently blocking progress.
        next_steps: What should be done next session.
    """
    sessions_dir = get_sessions_dir()
    ts = _now_iso()
    slug = ts.replace(":", "-").replace("+", "")

    # Collect any existing notes
    current_file = sessions_dir / "current.jsonl"
    notes: list[dict] = []
    if current_file.exists():
        for line in current_file.read_text().splitlines():
            line = line.strip()
            if line:
                notes.append(json.loads(line))

    # Build markdown summary
    lines = [
        f"# Session Summary — {ts}",
        "",
        "## Accomplished",
        accomplished,
    ]
    if decisions:
        lines += ["", "## Decisions", decisions]
    if blockers:
        lines += ["", "## Blockers", blockers]
    if next_steps:
        lines += ["", "## Next Steps", next_steps]

    if notes:
        lines += ["", "## Session Notes"]
        for note in notes:
            lines.append(f"- **[{note['category']}]** {note['content']} _{note['timestamp']}_")

    lines.append("")  # trailing newline

    summary_file = sessions_dir / f"session-{slug}.md"
    summary_file.write_text("\n".join(lines))

    # Clean up current notes
    if current_file.exists():
        current_file.unlink()

    return f"Session summary saved to {summary_file.name} ({len(notes)} notes folded in)."


@mcp.tool()
def load_previous_session() -> str:
    """Load the most recent session summary and any orphaned notes from a crashed/unsaved session.
    Use this at the start of a new coding session to restore context."""
    sessions_dir = get_sessions_dir()

    # Find latest summary
    summaries = sorted(sessions_dir.glob("session-*.md"))
    result_parts: list[str] = []

    if summaries:
        latest = summaries[-1]
        result_parts.append(latest.read_text())
    else:
        result_parts.append("No previous session summaries found.")

    # Check for orphaned notes
    current_file = sessions_dir / "current.jsonl"
    if current_file.exists():
        notes_text = current_file.read_text().strip()
        if notes_text:
            result_parts.append("\n---\n## Unsaved Notes from Last Session")
            for line in notes_text.splitlines():
                note = json.loads(line)
                result_parts.append(f"- **[{note['category']}]** {note['content']} _{note['timestamp']}_")

    return "\n".join(result_parts)


@mcp.tool()
def get_current_notes() -> str:
    """Read all notes saved during the current session (from current.jsonl).
    Useful for reviewing what's been captured so far before saving a summary."""
    sessions_dir = get_sessions_dir()
    current_file = sessions_dir / "current.jsonl"

    if not current_file.exists():
        return "No notes saved in the current session yet."

    notes_text = current_file.read_text().strip()
    if not notes_text:
        return "No notes saved in the current session yet."

    lines = ["## Current Session Notes"]
    for raw in notes_text.splitlines():
        note = json.loads(raw)
        lines.append(f"- **[{note['category']}]** {note['content']} _{note['timestamp']}_")

    return "\n".join(lines)


@mcp.tool()
def delete_session_data(confirm: str) -> str:
    """Delete ALL session data (.claude-sessions/ contents) for the current project.
    This is irreversible.

    Args:
        confirm: Must be exactly 'yes' to proceed.
    """
    if confirm != "yes":
        return "Deletion cancelled. Pass confirm='yes' to delete all session data."

    sessions_dir = get_sessions_dir()
    deleted = 0
    for f in sessions_dir.iterdir():
        if f.is_file():
            f.unlink()
            deleted += 1

    return f"Deleted {deleted} file(s) from {sessions_dir}."


if __name__ == "__main__":
    mcp.run(transport="stdio")
