"""Operations shared by the command line and the AI tool server."""

from __future__ import annotations

import shutil
import tempfile
from datetime import date, timedelta
from pathlib import Path

from . import agent, core


def table_for(name: str | None) -> core.Table:
    if not name:
        return agent.TABLES[0]
    for table in agent.TABLES:
        if name in (table.file, table.file.removesuffix(".csv")):
            return table
    raise core.DataError(f"unknown file '{name}'. Files: {', '.join(t.file for t in agent.TABLES)}")


def analyse(folder: Path, today: date):
    """Summary, all current actions and the ids that are snoozed."""
    settings = core.load_settings(folder, agent.DEFAULTS)
    summary, actions = agent.analyse(folder, today, settings)
    unique = {}
    for action in sorted(actions, key=lambda a: (-a.score, a.title)):
        unique.setdefault(action.id, action)
    return summary, list(unique.values()), core.load_done(folder, today)


def init(folder: Path) -> list[str]:
    """Create empty data files without touching existing ones."""
    folder.mkdir(parents=True, exist_ok=True)
    made = []
    for table in agent.TABLES:
        path = folder / table.file
        if not path.exists():
            core.write_raw(path, table.names, [])
            made.append(table.file)
    return made


def _commit(folder: Path, table: core.Table, headers, rows, today: date) -> None:
    """Write a file only if the whole data folder still reads correctly afterwards."""
    with tempfile.TemporaryDirectory() as tmp:
        trial = Path(tmp)
        for other in agent.TABLES:
            source = folder / other.file
            if source.is_file():
                shutil.copyfile(source, trial / other.file)
            else:
                core.write_raw(trial / other.file, other.names, [])
        if (folder / "config.json").is_file():
            shutil.copyfile(folder / "config.json", trial / "config.json")
        core.write_raw(trial / table.file, headers, rows)
        analyse(trial, today)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / table.file
    if path.is_file():
        shutil.copyfile(path, path.with_name(path.name + ".bak"))
    core.write_raw(path, headers, rows)


def _check_keys(table: core.Table, values: dict) -> None:
    unknown = [k for k in values if k not in table.names]
    if unknown:
        raise core.DataError(f"unknown field(s): {', '.join(unknown)}. Fields: {', '.join(table.names)}")


def _current(folder: Path, table: core.Table):
    path = folder / table.file
    if path.is_file():
        headers, raw = core.read_raw(path)
        return headers or list(table.names), [row for _, row in raw]
    return list(table.names), []


def add(folder: Path, file: str | None, values: dict[str, str], today: date) -> str:
    table = table_for(file)
    _check_keys(table, values)
    clean = {f.name: core.clean_value(f, str(values.get(f.name, "")), "new row") for f in table.fields}
    headers, rows = _current(folder, table)
    columns = core.match_headers(table, headers)
    for name in table.names:
        if name not in columns:
            headers.append(name)
            columns[name] = name
    rows.append({columns[name]: value for name, value in clean.items()})
    _commit(folder, table, headers, rows, today)
    return f"Added 1 row to {table.file}"


def update(folder: Path, file: str | None, where: dict[str, str], values: dict[str, str],
           today: date, everything: bool = False) -> str:
    table = table_for(file)
    _check_keys(table, where)
    _check_keys(table, values)
    if not where or not values:
        raise core.DataError("update needs at least one --where condition and one field=value")
    headers, rows = _current(folder, table)
    columns = core.match_headers(table, headers)
    hits = [r for r in rows if all(
        (r.get(columns.get(k, "")) or "").strip().casefold() == str(v).strip().casefold()
        for k, v in where.items())]
    if not hits:
        raise core.DataError("no row matches those conditions")
    if len(hits) > 1 and not everything:
        raise core.DataError(f"{len(hits)} rows match. Narrow the conditions or use --all.")
    for field in table.fields:
        if field.name in values:
            value = core.clean_value(field, str(values[field.name]), "update")
            if field.name not in columns:
                headers.append(field.name)
                columns[field.name] = field.name
            for row in hits:
                row[columns[field.name]] = value
    _commit(folder, table, headers, rows, today)
    return f"Updated {len(hits)} row(s) in {table.file}"


def import_file(folder: Path, source: Path, file: str | None, mapping: dict[str, str],
                date_format: str | None, mode: str, today: date) -> str:
    """Bring another CSV export into a data file. mode is 'new', 'append' or 'replace'."""
    table = table_for(file)
    headers, raw = core.read_raw(source)
    columns = core.match_headers(table, headers, mapping)
    missing = [f.name for f in table.fields if f.required and f.name not in columns]
    if missing:
        raise core.DataError(f"could not find column(s) for: {', '.join(missing)}. "
                             f"Use --map field=\"Column\". Columns found: {', '.join(headers)}")
    incoming = []
    for line, row in raw:
        if not any((v or "").strip() for k, v in row.items() if k is not None):
            continue
        where = f"{source.name} line {line}"
        clean = {}
        for field in table.fields:
            value = (row.get(columns.get(field.name, ""), "") or "").strip()
            if value and date_format and field.kind == "date":
                value = core.convert_date(value, date_format, where)
            clean[field.name] = core.clean_value(field, value, where)
        incoming.append(clean)
    old_headers, old = _current(folder, table)
    if old and mode == "new":
        raise core.DataError(f"{table.file} already has data. Use --append or --replace.")
    if mode == "append" and old:
        known = core.match_headers(table, old_headers)
        for name in table.names:
            if name not in known:
                old_headers.append(name)
                known[name] = name
        rows = old + [{known[k]: v for k, v in row.items()} for row in incoming]
        _commit(folder, table, old_headers, rows, today)
    else:
        _commit(folder, table, list(table.names), incoming, today)
    ignored = [h for h in headers if h not in columns.values()]
    note = f" Columns not used: {', '.join(ignored)}." if ignored else ""
    return f"Imported {len(incoming)} row(s) into {table.file}.{note}"


def snooze(folder: Path, action_id: str, days: int, today: date) -> str:
    _, actions, _ = analyse(folder, today)
    if action_id not in {a.id for a in actions}:
        raise core.DataError(f"no current action has id {action_id}")
    days = max(1, min(days, 3650))
    core.set_snooze(folder, action_id, today + timedelta(days=days), today)
    return f"Snoozed {action_id} for {days} day(s)"


def unsnooze(folder: Path, action_id: str, today: date) -> str:
    if action_id not in core.load_done(folder, today):
        raise core.DataError(f"{action_id} is not snoozed")
    core.set_snooze(folder, action_id, None, today)
    return f"Restored {action_id}"
