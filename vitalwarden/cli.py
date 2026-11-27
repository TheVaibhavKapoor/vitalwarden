"""Command line interface."""

from __future__ import annotations

import argparse
import sys
import time
from datetime import date
from pathlib import Path

from . import __version__, agent, core, mcp, report, store


def pairs(items: list[str]) -> dict[str, str]:
    result = {}
    for item in items:
        key, separator, value = item.partition("=")
        if not separator or not key.strip():
            raise core.DataError(f"expected field=value, got '{item}'")
        result[key.strip()] = value
    return result


def emit(text: str, out: Path | None) -> None:
    if out:
        out.write_text(text, encoding="utf-8")
        print(f"Wrote {out}")
    else:
        print(text, end="")


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog=agent.NAME, description=agent.__doc__)
    root.add_argument("--version", action="version", version=f"{agent.NAME} {__version__}")
    sub = root.add_subparsers(dest="command", required=True, metavar="command")

    def command(name: str, text: str, folder: str = "data") -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=text, description=text)
        p.add_argument("--data", type=Path, default=Path(folder), help=f"data folder (default: {folder})")
        p.add_argument("--today", type=date.fromisoformat, default=None, help="pretend date, YYYY-MM-DD")
        return p

    command("demo", "create sample data and show a brief", "demo-data")
    command("init", "create empty data files")
    command("check", "check your data files for mistakes")
    command("schema", "show the files and columns")
    p = command("run", "print today's brief")
    p.add_argument("--format", choices=report.FORMATS, default="md")
    p.add_argument("--out", type=Path)
    p = command("watch", "keep the brief up to date while running")
    p.add_argument("--format", choices=report.FORMATS, default="md")
    p.add_argument("--out", type=Path)
    p.add_argument("--every", type=int, default=300, help="seconds between checks (minimum 5)")
    p = command("add", "add one row: field=value ...")
    p.add_argument("--file")
    p.add_argument("values", nargs="+", metavar="field=value")
    p = command("update", "change rows: --where field=value field=value ...")
    p.add_argument("--file")
    p.add_argument("--where", action="append", required=True, metavar="field=value")
    p.add_argument("--all", action="store_true", help="allow changing several rows")
    p.add_argument("values", nargs="+", metavar="field=value")
    p = command("import", "import a CSV export")
    p.add_argument("source", type=Path)
    p.add_argument("--file")
    p.add_argument("--map", action="append", default=[], metavar="field=Column")
    p.add_argument("--date-format", help="for example %%d/%%m/%%Y")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--append", action="store_true")
    group.add_argument("--replace", action="store_true")
    p = command("snooze", "hide one action for some days")
    p.add_argument("id")
    p.add_argument("--days", type=int, default=7)
    p = command("unsnooze", "show a snoozed action again")
    p.add_argument("id")
    p = command("mcp", "run as a tool server for AI assistants (MCP over stdio)")
    p.add_argument("--allow-writes", action="store_true", help="let the assistant add, update and snooze")
    return root


def watch(args) -> None:
    out = args.out or Path(f"brief.{args.format}")
    names = [t.file for t in agent.TABLES] + ["config.json", ".state.json"]
    seen = None
    print(f"Watching {args.data}. Press Ctrl+C to stop.")
    while True:
        now = args.today or date.today()
        stamp = (now, tuple((args.data / n).stat().st_mtime_ns if (args.data / n).exists() else 0 for n in names))
        if stamp != seen:
            try:
                emit(report.build(args.data, now, args.format), out)
            except (core.DataError, OSError) as error:
                print(f"error: {error}", file=sys.stderr)
            seen = stamp
        time.sleep(max(5, args.every))


def dispatch(args, today: date) -> None:
    name = args.command
    if name == "demo":
        args.data.mkdir(parents=True, exist_ok=True)
        existing = [t.file for t in agent.TABLES if (args.data / t.file).exists()]
        if existing:
            raise core.DataError(f"{args.data} already has {', '.join(existing)}; not overwriting")
        agent.write_demo(args.data, today)
        emit(report.build(args.data, today), None)
    elif name == "init":
        made = store.init(args.data)
        print(f"Created {', '.join(made)} in {args.data}" if made else "Data files already exist; nothing changed.")
    elif name == "schema":
        for table in agent.TABLES:
            print(table.file)
            for field in table.fields:
                extra = f" ({', '.join(field.choices)})" if field.choices else ""
                required = ", required" if field.required else ""
                print(f"  {field.name:<14} {field.kind}{required}: {field.help}{extra}")
    elif name == "check":
        for table in agent.TABLES:
            print(f"{table.file}: {len(core.read_table(args.data, table))} row(s) OK")
        store.analyse(args.data, today)
        print("All data is readable.")
    elif name == "run":
        emit(report.build(args.data, today, args.format), args.out)
    elif name == "watch":
        watch(args)
    elif name == "add":
        print(store.add(args.data, args.file, pairs(args.values), today))
    elif name == "update":
        print(store.update(args.data, args.file, pairs(args.where), pairs(args.values), today, args.all))
    elif name == "import":
        mode = "append" if args.append else "replace" if args.replace else "new"
        print(store.import_file(args.data, args.source, args.file, pairs(args.map), args.date_format, mode, today))
    elif name == "snooze":
        print(store.snooze(args.data, args.id, args.days, today))
    elif name == "unsnooze":
        print(store.unsnooze(args.data, args.id, today))
    elif name == "mcp":
        mcp.serve(args.data, args.allow_writes, args.today)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    args = parser().parse_args(argv)
    try:
        dispatch(args, args.today or date.today())
    except (core.DataError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
