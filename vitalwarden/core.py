"""Shared engine: schemas, CSV reading and writing, settings and snoozing."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path


class DataError(Exception):
    """A problem with the user's data, reported with file and line."""


@dataclass(frozen=True)
class Field:
    name: str
    help: str
    kind: str = "text"  # text, date, number or choice
    required: bool = False
    aliases: tuple = ()
    choices: tuple = ()
    choice_aliases: tuple = ()  # pairs of (spelling, canonical choice)


@dataclass(frozen=True)
class Table:
    file: str
    fields: tuple

    @property
    def names(self) -> list[str]:
        return [f.name for f in self.fields]


@dataclass(frozen=True)
class Action:
    score: int
    title: str
    why: str

    @property
    def id(self) -> str:
        return hashlib.sha1(self.title.encode("utf-8")).hexdigest()[:8]

    @property
    def priority(self) -> str:
        return "high" if self.score >= 75 else "medium" if self.score >= 55 else "low"


def normal(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


def match_headers(table: Table, headers: list[str], mapping: dict[str, str] | None = None) -> dict[str, str]:
    """Return {field name: header in the file}. Explicit mapping wins, then names, then aliases."""
    mapping = mapping or {}
    found: dict[str, str] = {}
    for key, header in mapping.items():
        if key not in table.names:
            raise DataError(f"unknown field '{key}'. Fields: {', '.join(table.names)}")
        if header not in headers:
            raise DataError(f"column '{header}' is not in the file. Columns: {', '.join(headers)}")
        found[key] = header
    lookup: dict[str, str] = {}
    for header in headers:
        lookup.setdefault(normal(header), header)
    for pick in (lambda f: (f.name,), lambda f: f.aliases):
        for field in table.fields:
            for candidate in pick(field):
                header = lookup.get(normal(candidate))
                if field.name not in found and header is not None and header not in found.values():
                    found[field.name] = header
    return found


_GROUPED = re.compile(r"^(\d{1,3}(,\d{3})+|\d{1,2}(,\d{2})*,\d{3})(\.\d+)?$")


def clean_value(field: Field, raw: str, where: str) -> str:
    """Validate one cell and return it in its standard form."""
    value = (raw or "").strip()
    if not value:
        if field.required:
            raise DataError(f"{where}: '{field.name}' is required")
        return ""
    if field.kind == "date":
        head = value[:10]
        if len(value) > 10 and value[10] not in " T":
            head = value
        try:
            return date.fromisoformat(head).isoformat()
        except ValueError:
            raise DataError(f"{where}: '{field.name}' must be YYYY-MM-DD, got '{value}'") from None
    if field.kind == "number":
        text = value.lstrip("$€£₹ ").strip()
        if _GROUPED.match(text):
            text = text.replace(",", "")
        try:
            number = float(text)
        except ValueError:
            raise DataError(f"{where}: '{field.name}' must be a number, got '{value}'") from None
        if number < 0 or not math.isfinite(number):
            raise DataError(f"{where}: '{field.name}' must be zero or more")
        return text
    if field.kind == "choice":
        key = normal(value)
        for choice in field.choices:
            if normal(choice) == key:
                return choice
        for spelling, choice in field.choice_aliases:
            if normal(spelling) == key:
                return choice
        raise DataError(f"{where}: '{field.name}' must be one of {', '.join(field.choices)}, got '{value}'")
    return value


def read_raw(path: Path) -> tuple[list[str], list[tuple[int, dict[str, str]]]]:
    """Headers and (line number, row) pairs exactly as stored."""
    if not path.is_file():
        raise DataError(f"{path} not found. Run 'init' for empty files or 'demo' for sample data.")
    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            headers = list(reader.fieldnames or [])
            rows = [(reader.line_num, row) for row in reader]
    except UnicodeDecodeError:
        raise DataError(f"{path.name}: save the file as UTF-8") from None
    except csv.Error as error:
        raise DataError(f"{path.name}: not a readable CSV file ({error})") from None
    return headers, rows


def read_table(folder: Path, table: Table) -> list[dict[str, str]]:
    """Validated rows keyed by standard field names."""
    headers, raw = read_raw(folder / table.file)
    columns = match_headers(table, headers)
    missing = [f.name for f in table.fields if f.required and f.name not in columns]
    if missing:
        raise DataError(f"{table.file}: missing column(s): {', '.join(missing)}")
    rows = []
    for line, source in raw:
        if not any((v or "").strip() for k, v in source.items() if k is not None):
            continue
        where = f"{table.file} line {line}"
        row = {f.name: clean_value(f, source.get(columns.get(f.name, ""), ""), where) for f in table.fields}
        row["_where"] = where
        rows.append(row)
    return rows


def write_raw(path: Path, headers: list[str], rows: list[dict[str, str]]) -> None:
    """Replace a CSV file in one step."""
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, extrasaction="ignore", restval="")
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temp, path)


def write_csv(path: Path, columns: list[str], rows: list[list[object]]) -> None:
    write_raw(path, columns, [dict(zip(columns, row)) for row in rows])


def days_ago(today: date, n: int) -> str:
    return (today - timedelta(days=n)).isoformat()


def age(today: date, iso: str) -> int:
    return (today - date.fromisoformat(iso)).days


def convert_date(value: str, pattern: str, where: str) -> str:
    try:
        return datetime.strptime(value.strip(), pattern).date().isoformat()
    except ValueError:
        raise DataError(f"{where}: '{value}' does not match the date format {pattern}") from None


def read_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, UnicodeDecodeError):
        raise DataError(f"{path.name} is damaged or not valid JSON") from None
    if not isinstance(data, dict):
        raise DataError(f"{path.name} must contain a JSON object")
    return data


def load_settings(folder: Path, defaults: dict) -> dict:
    """Thresholds from config.json laid over the defaults."""
    data = read_json(folder / "config.json")
    unknown = [k for k in data if k != "thresholds"]
    thresholds = data.get("thresholds", {})
    if unknown or not isinstance(thresholds, dict):
        raise DataError('config.json may only contain {"thresholds": {...}}')
    settings = dict(defaults)
    for key, value in thresholds.items():
        if key not in defaults:
            raise DataError(f"config.json: unknown threshold '{key}'. Known: {', '.join(defaults)}")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0 or not math.isfinite(value):
            raise DataError(f"config.json: '{key}' must be a number, zero or more")
        settings[key] = value
    return settings


def load_done(folder: Path, today: date) -> set[str]:
    """Ids snoozed until a date after today."""
    path = folder / ".state.json"
    try:
        return {key for key, until in read_json(path).items() if date.fromisoformat(until) > today}
    except (ValueError, TypeError, DataError):
        raise DataError(f"{path} is damaged. Delete it to reset snoozed actions.") from None


def set_snooze(folder: Path, action_id: str, until: date | None, today: date) -> None:
    load_done(folder, today)  # validates an existing file
    path = folder / ".state.json"
    state = read_json(path)
    if until is None:
        state.pop(action_id, None)
    else:
        state[action_id] = until.isoformat()
    path.write_text(json.dumps(state, indent=2), encoding="utf-8")
