"""Watches your daily health log and points out changes from your own baseline. Not medical advice."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from . import core
from .core import Action

NAME = "vitalwarden"
FILES = ("health.csv",)
COLUMNS = ["date", "sleep_hours", "steps", "resting_hr", "water_litres", "mood"]
METRICS = COLUMNS[1:]


def average(rows, metric):
    values = [r[metric] for r in rows if r[metric] is not None]
    return sum(values) / len(values) if len(values) >= 3 else None


def analyse(folder: Path, today: date):
    days = {}
    for row in core.read_csv(folder / "health.csv", COLUMNS):
        when = core.as_date(row, "date")
        if when > today:
            continue
        if when in days:
            raise core.DataError(f"{row['_where']}: {when} appears twice")
        entry = {m: (core.as_number(row, m) if row[m] else None) for m in METRICS}
        if entry["sleep_hours"] is not None and entry["sleep_hours"] > 24:
            raise core.DataError(f"{row['_where']}: sleep_hours cannot exceed 24")
        if entry["mood"] is not None and not 1 <= entry["mood"] <= 5:
            raise core.DataError(f"{row['_where']}: mood must be 1 to 5")
        days[when] = entry
    week = [v for k, v in days.items() if (today - k).days < 7]
    base = [v for k, v in days.items() if 7 <= (today - k).days < 35]
    summary, actions = ["This is not medical advice. Talk to a clinician about symptoms or concerns."], []
    gap = min(((today - k).days for k in days), default=None)
    if gap is None or gap > 2:
        actions.append(Action(90, "Log today's numbers",
                              "No entries yet." if gap is None else f"Last entry was {gap} days ago."))
    for metric in METRICS:
        now = average(week, metric)
        if now is not None:
            summary.append(f"{metric.replace('_', ' ')}: {now:,.1f} (7-day average)")
    sleep, steps, heart = (average(week, m) for m in ("sleep_hours", "steps", "resting_hr"))
    if sleep is not None and sleep < 7:
        actions.append(Action(80, "Protect your sleep", f"Average {sleep:.1f} h this week, below 7 h."))
    old_steps = average(base, "steps")
    if steps is not None and old_steps and steps < 0.75 * old_steps:
        actions.append(Action(60, "Take a walk",
                              f"Steps average {steps:,.0f}, against your earlier {old_steps:,.0f}."))
    old_heart = average(base, "resting_hr")
    if heart is not None and old_heart and heart - old_heart >= 5:
        actions.append(Action(75, "Check your resting heart rate",
                              f"Average {heart:.0f}, up from your earlier {old_heart:.0f}. Rest, illness, stress "
                              "and measurement can all matter; see a clinician if it persists."))
    water, old_water = average(week, "water_litres"), average(base, "water_litres")
    if water is not None and old_water and water < 0.75 * old_water:
        actions.append(Action(40, "Refill your water", f"{water:.1f} L a day, against your earlier {old_water:.1f} L."))
    mood, old_mood = average(week, "mood"), average(base, "mood")
    if mood is not None and old_mood and old_mood - mood >= 1:
        actions.append(Action(70, "Check in with yourself",
                              f"Mood averaged {mood:.1f}, down from {old_mood:.1f}. Consider talking to someone you trust."))
    return summary, actions


def write_demo(folder: Path, today: date) -> None:
    rows = []
    for n in range(34, -1, -1):
        recent = n < 7
        rows.append([core.days_ago(today, n), 6.1 if recent else 7.4, 4200 if recent else 8300,
                     68 if recent else 61, 1.4 if recent else 2.3, 3 if recent else 4])
    core.write_csv(folder / "health.csv", COLUMNS, rows)
