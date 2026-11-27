"""Shared engine: read CSV files, keep state, render the brief."""

from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path


class DataError(Exception):
    """A problem with the user's data, reported with file and line."""


@dataclass(frozen=True)
class Action:
    score: int
    title: str
    why: str

    @property
    def id(self) -> str:
        return hashlib.sha1(self.title.encode("utf-8")).hexdigest()[:8]


def read_csv(path: Path, columns: list[str]) -> list[dict[str, str]]:
    if not path.is_file():
        raise DataError(f"{path} not found. Run the 'demo' command to see the format.")
    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            missing = [c for c in columns if c not in (reader.fieldnames or [])]
            if missing:
                raise DataError(f"{path.name}: missing column(s): {', '.join(missing)}")
            rows = []
            for row in reader:
                clean = {c: (row.get(c) or "").strip() for c in columns}
                clean["_where"] = f"{path.name} line {reader.line_num}"
                rows.append(clean)
            return rows
    except UnicodeDecodeError:
        raise DataError(f"{path.name}: save the file as UTF-8") from None


def as_date(row: dict[str, str], column: str) -> date:
    try:
        return date.fromisoformat(row[column])
    except ValueError:
        raise DataError(f"{row['_where']}: '{column}' must be YYYY-MM-DD, got '{row[column]}'") from None


def as_number(row: dict[str, str], column: str) -> float:
    try:
        value = float(row[column])
    except ValueError:
        raise DataError(f"{row['_where']}: '{column}' must be a number, got '{row[column]}'") from None
    if value < 0 or value != value or value == float("inf"):
        raise DataError(f"{row['_where']}: '{column}' must be zero or more")
    return value


def write_csv(path: Path, columns: list[str], rows: list[list[object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(rows)


def days_ago(today: date, n: int) -> str:
    return (today - timedelta(days=n)).isoformat()


def load_done(folder: Path, today: date) -> set[str]:
    """Ids snoozed until a date after today."""
    path = folder / ".state.json"
    if not path.is_file():
        return set()
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        return {key for key, until in state.items() if date.fromisoformat(until) > today}
    except (ValueError, TypeError, AttributeError):
        raise DataError(f"{path} is damaged. Delete it to reset snoozed actions.") from None


def snooze(folder: Path, action_id: str, today: date, days: int) -> None:
    load_done(folder, today)  # validates an existing file
    path = folder / ".state.json"
    state = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    state[action_id] = (today + timedelta(days=days)).isoformat()
    path.write_text(json.dumps(state, indent=2), encoding="utf-8")


def render(name: str, today: date, summary: list[str], actions: list[Action]) -> str:
    lines = [f"# {name} brief for {today.isoformat()}", ""]
    lines += [f"- {item}" for item in summary]
    lines += ["", "## Do next", ""]
    if not actions:
        lines.append("Nothing needs attention.")
    for number, action in enumerate(sorted(actions, key=lambda a: (-a.score, a.title)), 1):
        lines.append(f"{number}. **{action.title}** `{action.id}`")
        lines.append(f"   {action.why}")
    return "\n".join(lines) + "\n"
