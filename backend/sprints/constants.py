"""
Constants for the sprints app.

Single server-side mapping for sprint board columns (architecture.md §4).
"""

BOARD_COLUMNS = {
    "todo": ["Open"],
    "in_progress": ["In Progress", "Testing"],
    "done": ["Resolved", "Closed"],
}

BOARD_COLUMN_LABELS = {
    "todo": "To Do",
    "in_progress": "In Progress",
    "done": "Done",
}

