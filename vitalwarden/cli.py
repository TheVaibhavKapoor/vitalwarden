"""Command line: demo, run, watch, snooze."""

from __future__ import annotations

import argparse
import csv
import sys
import time
from datetime import date
from pathlib import Path

from . import agent, core


def build_brief(folder: Path, today: date) -> str:
    summary, actions = agent.analyse(folder, today)
    hidden = core.load_done(folder, today)
    return core.render(agent.NAME, today, summary, [a for a in actions if a.id not in hidden])


def emit(text: str, out: Path | None) -> None:
    if out:
        out.write_text(text, encoding="utf-8")
        print(f"Wrote {out}")
    else:
        print(text, end="")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(prog=agent.NAME, description=agent.__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("demo", "create sample data and show a brief"), ("run", "print today's brief"),
                       ("watch", "keep running; rewrite the brief when data or the date changes"),
                       ("snooze", "hide one action for some days")):
        p = sub.add_parser(name, help=text)
        p.add_argument("--data", type=Path, default=Path("demo-data" if name == "demo" else "data"))
        p.add_argument("--today", type=date.fromisoformat, default=None, help="YYYY-MM-DD")
        if name in ("run", "watch"):
            p.add_argument("--out", type=Path, default=Path("brief.md") if name == "watch" else None)
        if name == "watch":
            p.add_argument("--every", type=int, default=300, help="seconds between checks")
        if name == "snooze":
            p.add_argument("id")
            p.add_argument("--days", type=int, default=7)
    args = parser.parse_args(argv)
    today = args.today or date.today()
    try:
        if args.command == "demo":
            args.data.mkdir(parents=True, exist_ok=True)
            existing = [f for f in agent.FILES if (args.data / f).exists()]
            if existing:
                raise core.DataError(f"{args.data} already has {', '.join(existing)}; not overwriting")
            agent.write_demo(args.data, today)
            emit(build_brief(args.data, today), None)
        elif args.command == "run":
            emit(build_brief(args.data, today), args.out)
        elif args.command == "snooze":
            _, actions = agent.analyse(args.data, today)
            if args.id not in {a.id for a in actions}:
                raise core.DataError(f"no current action has id {args.id}")
            core.snooze(args.data, args.id, today, max(1, args.days))
            print(f"Snoozed {args.id} for {max(1, args.days)} day(s)")
        else:
            seen = None
            while True:
                now = args.today or date.today()
                stamp = (now, tuple((args.data / f).stat().st_mtime_ns if (args.data / f).exists() else 0
                                    for f in (*agent.FILES, ".state.json")))
                if stamp != seen:
                    try:
                        emit(build_brief(args.data, now), args.out)
                    except (core.DataError, OSError, csv.Error) as error:
                        print(f"error: {error}", file=sys.stderr)
                    seen = stamp
                time.sleep(max(5, args.every))
    except (core.DataError, OSError, csv.Error) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
