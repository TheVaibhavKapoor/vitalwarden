"""Watches your daily health log and points out changes from your own baseline. Not medical advice."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from . import core
from .core import Action, Field, Table

NAME = "vitalwarden"
COLOUR = "#14b8a6"
TABLES = (Table("health.csv", (
    Field("date", "day of the entry", "date", True, ("Day",)),
    Field("sleep_hours", "hours slept (0 to 24)", "number", aliases=("Sleep", "Sleep (hours)", "Hours Slept")),
    Field("steps", "steps walked", "number", aliases=("Step Count", "Total Steps")),
    Field("resting_hr", "resting heart rate", "number", aliases=("Resting Heart Rate", "RHR")),
    Field("water_litres", "water in litres", "number", aliases=("Water", "Water (L)", "Water Liters")),
    Field("mood", "1 (low) to 5 (great)", "number", aliases=("Mood Score",)),
)),)
METRICS = TABLES[0].names[1:]
DEFAULTS = {"sleep_hours_min": 7, "drop_percent": 25, "heart_rate_rise": 5, "mood_drop": 1, "log_gap_days": 2}


def read_days(folder: Path, today: date) -> dict:
    days = {}
    for row in core.read_table(folder, TABLES[0]):
        ago = core.age(today, row["date"])
        entry = {m: (float(row[m]) if row[m] else None) for m in METRICS}
        if entry["sleep_hours"] is not None and entry["sleep_hours"] > 24:
            raise core.DataError(f"{row['_where']}: sleep_hours cannot exceed 24")
        if entry["mood"] is not None and not 1 <= entry["mood"] <= 5:
            raise core.DataError(f"{row['_where']}: mood must be 1 to 5")
        if ago < 0:
            continue
        if ago in days:
            raise core.DataError(f"{row['_where']}: {row['date']} appears twice")
        days[ago] = entry
    return days


def average(rows, metric):
    values = [r[metric] for r in rows if r[metric] is not None]
    return sum(values) / len(values) if len(values) >= 3 else None


def analyse(folder: Path, today: date, settings: dict):
    days = read_days(folder, today)
    week = [v for k, v in days.items() if k < 7]
    base = [v for k, v in days.items() if 7 <= k < 35]
    summary, actions = ["This is not medical advice. Talk to a clinician about symptoms or concerns."], []
    gap = min(days, default=None)
    if gap is None or gap > settings["log_gap_days"]:
        actions.append(Action(90, "Log today's numbers",
                              "No entries yet." if gap is None else f"Last entry was {gap} days ago."))
    for metric in METRICS:
        now = average(week, metric)
        if now is not None:
            label = metric.replace("_", " ")
            summary.append(f"{label}: {now:,.0f}" if metric in ("steps", "resting_hr") else f"{label}: {now:.1f}")
    if len(summary) > 1:
        summary.insert(1, "Figures are 7-day averages.")
    sleep, steps, heart, water, mood = (average(week, m) for m in
                                        ("sleep_hours", "steps", "resting_hr", "water_litres", "mood"))
    low = 1 - min(settings["drop_percent"], 100) / 100
    if sleep is not None and sleep < settings["sleep_hours_min"]:
        actions.append(Action(80, "Protect your sleep",
                              f"Average {sleep:.1f} h this week, below {settings['sleep_hours_min']:g} h."))
    old = average(base, "steps")
    if steps is not None and old and steps < low * old:
        actions.append(Action(60, "Take a walk", f"Steps average {steps:,.0f}, against your earlier {old:,.0f}."))
    old = average(base, "resting_hr")
    if heart is not None and old and heart - old >= settings["heart_rate_rise"]:
        actions.append(Action(75, "Check your resting heart rate",
                              f"Average {heart:.0f}, up from your earlier {old:.0f}. Rest, illness, stress "
                              "and measurement can all matter; see a clinician if it persists."))
    old = average(base, "water_litres")
    if water is not None and old and water < low * old:
        actions.append(Action(40, "Refill your water", f"{water:.1f} L a day, against your earlier {old:.1f} L."))
    old = average(base, "mood")
    if mood is not None and old and old - mood >= settings["mood_drop"]:
        actions.append(Action(70, "Check in with yourself",
                              f"Mood averaged {mood:.1f}, down from {old:.1f}. Consider talking to someone you trust."))
    return summary, actions


def charts(folder: Path, today: date):
    days = read_days(folder, today)

    def series(metric):
        return [(core.days_ago(today, n)[5:], days[n][metric]) for n in range(13, -1, -1)
                if n in days and days[n][metric] is not None]

    return [("Sleep hours, last 14 days", series("sleep_hours")), ("Steps, last 14 days", series("steps"))]


def write_demo(folder: Path, today: date) -> None:
    rows = []
    for n in range(34, -1, -1):
        recent = n < 7
        wobble = n % 3
        rows.append([core.days_ago(today, n), (5.8 if recent else 7.2) + wobble / 5,
                     (3900 if recent else 8000) + wobble * 300, (67 if recent else 60) + wobble,
                     1.4 if recent else 2.3, 3 if recent else 4])
    core.write_csv(folder / "health.csv", TABLES[0].names,
                   [[r[0], round(r[1], 1), *r[2:]] for r in rows])
