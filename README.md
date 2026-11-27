![vitalwarden](assets/banner.svg)

[![CI](https://github.com/TheVaibhavKapoor/vitalwarden/actions/workflows/ci.yml/badge.svg)](https://github.com/TheVaibhavKapoor/vitalwarden/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-blue)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

**Reads your daily log and points out changes from your own baseline in sleep, steps, resting heart rate, water and mood.**

It is a small rule-based agent: leave it running and it rewrites your brief whenever your data or the date changes. No AI model, no account, no network calls. Your data stays on your computer.

> Version 0.1: an early, deliberately simple release.

## Quickstart

```bash
git clone https://github.com/TheVaibhavKapoor/vitalwarden.git
cd vitalwarden
pip install .
vitalwarden demo
```

## Real output from the demo

Produced by `vitalwarden demo --today 2026-01-15` (all data is fictional):

```markdown
# vitalwarden brief for 2026-01-15

- This is not medical advice. Talk to a clinician about symptoms or concerns.
- sleep hours: 6.1 (7-day average)
- steps: 4,200.0 (7-day average)
- resting hr: 68.0 (7-day average)
- water litres: 1.4 (7-day average)
- mood: 3.0 (7-day average)

## Do next

1. **Protect your sleep** `f81b767e`
   Average 6.1 h this week, below 7 h.
2. **Check your resting heart rate** `0265bb6c`
   Average 68, up from your earlier 61. Rest, illness, stress and measurement can all matter; see a clinician if it persists.
3. **Check in with yourself** `c9c4b71f`
   Mood averaged 3.0, down from 4.0. Consider talking to someone you trust.
4. **Take a walk** `75be6cca`
   Steps average 4,200, against your earlier 8,300.
5. **Refill your water** `96c9c25e`
   1.4 L a day, against your earlier 2.3 L.
```

## Use your own data

Put your files in a folder called `data`, then:

```bash
vitalwarden run                      # print today's brief
vitalwarden watch --out brief.md     # keep running and keep brief.md current
vitalwarden snooze ID --days 7       # hide an action for a while
```

`health.csv`: `date, sleep_hours, steps, resting_hr, water_litres, mood` (mood 1 to 5; blank cells are allowed).

`demo` writes sample files you can copy; it never overwrites existing ones. The `data` folder is in `.gitignore`. Do not commit personal data.

## How it decides

Compares the last 7 days with the 28 days before (at least 3 values each). Flags sleep under 7 h, steps or water 25% lower, resting heart rate up 5 or more, and mood down 1 or more.

## Limitations

**Not a medical device and not medical advice.** It cannot diagnose anything. If you feel unwell, see a clinician; in an emergency call your local emergency number. `watch` runs only while the process is running.

## Roadmap

Importers for wearable export files, adjustable thresholds.

## The Warden family

[dealwarden](https://github.com/TheVaibhavKapoor/dealwarden) · [socialwarden](https://github.com/TheVaibhavKapoor/socialwarden) · [lifewarden](https://github.com/TheVaibhavKapoor/lifewarden)

## License

MIT © 2026 Vaibhav Kapoor
