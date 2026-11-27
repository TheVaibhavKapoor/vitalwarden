"""Turn an analysis into Markdown, JSON or a self-contained HTML dashboard."""

from __future__ import annotations

import json
from datetime import date
from html import escape
from pathlib import Path

from . import agent, store

FORMATS = ("md", "json", "html")


def build(folder: Path, today: date, fmt: str = "md") -> str:
    summary, actions, hidden = store.analyse(folder, today)
    shown = [a for a in actions if a.id not in hidden]
    snoozed = len(actions) - len(shown)
    if fmt == "json":
        return json.dumps({
            "agent": agent.NAME, "date": today.isoformat(), "summary": summary, "snoozed": snoozed,
            "actions": [{"id": a.id, "priority": a.priority, "title": a.title, "why": a.why} for a in shown],
        }, indent=2, ensure_ascii=False) + "\n"
    if fmt == "html":
        return dashboard(today, summary, shown, snoozed, agent.charts(folder, today))
    lines = [f"# {agent.NAME} brief for {today.isoformat()}", ""]
    lines += [f"- {item}" for item in summary]
    lines += ["", "## Do next", ""]
    if not shown:
        lines.append("Nothing needs attention.")
    for number, action in enumerate(shown, 1):
        lines.append(f"{number}. **{action.title}** `{action.id}` ({action.priority})")
        lines.append(f"   {action.why}")
    if snoozed:
        lines += ["", f"{snoozed} action(s) snoozed."]
    return "\n".join(lines) + "\n"


def number(value: float) -> str:
    return f"{value:,.0f}" if value >= 100 or value == int(value) else f"{value:.1f}"


def dashboard(today, summary, actions, snoozed, charts) -> str:
    cards = "".join(f"<li>{escape(item)}</li>" for item in summary)
    rows = "".join(
        f'<article class="{a.priority}"><span>{a.priority}</span><div><h3>{escape(a.title)}</h3>'
        f"<p>{escape(a.why)}</p></div><code>{a.id}</code></article>" for a in actions
    ) or "<p>Nothing needs attention.</p>"
    panels = ""
    for title, bars in charts:
        top = max((value for _, value in bars), default=0) or 1
        body = "".join(
            f'<div class="bar"><label>{escape(str(label))}</label><i><b style="width:{100 * value / top:.1f}%"></b></i>'
            f"<em>{number(value)}</em></div>" for label, value in bars) or "<p>No data yet.</p>"
        panels += f"<section><h2>{escape(title)}</h2>{body}</section>"
    note = f"<p>{snoozed} action(s) snoozed.</p>" if snoozed else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{agent.NAME} {today.isoformat()}</title><style>
body{{margin:0;background:#0b1020;color:#e2e8f0;font:15px/1.5 Segoe UI,Helvetica,Arial,sans-serif}}
main{{max-width:980px;margin:auto;padding:28px 20px}}h1{{margin:0;font-size:34px;color:{agent.COLOUR}}}h2{{font-size:18px}}
ul{{display:flex;flex-wrap:wrap;gap:10px;padding:0;list-style:none}}li,section,article{{background:#151c33;border-radius:12px;padding:12px 16px}}
article{{display:flex;gap:14px;align-items:center;margin-bottom:10px;border-left:5px solid #64748b}}
article div{{flex:1}}article h3{{margin:0;font-size:16px}}article p{{margin:2px 0 0;color:#94a3b8}}
article span{{width:62px;font-size:12px;text-transform:uppercase}}.high{{border-color:#ef4444}}.medium{{border-color:#f59e0b}}.low{{border-color:#38bdf8}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px;margin:18px 0}}
.bar{{display:flex;gap:8px;align-items:center;margin:6px 0}}label{{width:110px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
i{{flex:1;height:10px;background:#0b1020;border-radius:6px}}b{{display:block;height:100%;border-radius:6px;background:{agent.COLOUR}}}
em{{width:80px;text-align:right;font-style:normal}}code{{color:#64748b}}
</style></head><body><main>
<h1>{agent.NAME}</h1><p>Brief for {today.isoformat()}</p><ul>{cards}</ul>
<div class="grid">{panels}</div><h2>Do next</h2>{rows}{note}
</main></body></html>
"""
