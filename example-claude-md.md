# Session Memory

This project uses the session-memory MCP server for persistent context across sessions.

## When to use session memory tools

- **Start of session**: Call `load_previous_session` to restore context from the last session.
- **During work**: Call `save_note` when making decisions, hitting blockers, completing milestones, or noting TODOs. Use categories like `decision`, `progress`, `todo`, `blocker`, or `general`.
- **End of session**: When the user says "save session progress", "wrap up", or similar, call `save_session_summary` with what was accomplished, decisions made, any blockers, and next steps. Review current notes first with `get_current_notes` to make the summary comprehensive.
- **Cleanup**: Only call `delete_session_data` when the user explicitly asks to delete session history.
