<div align="center">

![vitalwarden](assets/banner.svg)

[![CI](https://github.com/TheVaibhavKapoor/vitalwarden/actions/workflows/ci.yml/badge.svg)](https://github.com/TheVaibhavKapoor/vitalwarden/actions/workflows/ci.yml)
[![Playground](https://img.shields.io/badge/playground-try_it_free-brightgreen)](https://thevaibhavkapoor.github.io/vitalwarden/)
![License: MIT](https://img.shields.io/badge/license-MIT-blue)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

### [**Try it in your browser, free, no sign-up →**](https://thevaibhavkapoor.github.io/vitalwarden/)

</div>

**Compares your last week with your own earlier baseline in sleep, steps, resting heart rate, water and mood.** Built for anyone keeping a simple daily health log.

![Dashboard from the sample data](assets/dashboard.png)

## Why use it

- **Free and private.** No account, no API key, no dependencies. The command line makes no network calls, and the playground processes your data in your browser tab.
- **Answers, not charts only.** A prioritised list of what to do next, each with the reason.
- **Your files.** Plain CSV in, Markdown, JSON or an HTML dashboard out.
- **Works with AI assistants.** An [MCP server](docs/mcp.md), a [skill](skills/vitalwarden/SKILL.md) and a [Claude Code agent](.claude/agents/vitalwarden.md) are included.

The checks are fixed rules, not an AI model, so the same data gives the same answer.

## Three ways to use it

| Way | How |
|---|---|
| Browser | [Open the playground](https://thevaibhavkapoor.github.io/vitalwarden/) |
| Command line | Install below |
| AI assistant | [Connect the MCP server](docs/mcp.md) |

## Install

```bash
git clone https://github.com/TheVaibhavKapoor/vitalwarden.git
cd vitalwarden
pip install .
vitalwarden demo
```

## Everyday commands

```bash
vitalwarden init                          # empty files in ./data
vitalwarden import export.csv            # bring in a CSV export
vitalwarden add date=2026-01-16 sleep_hours=7.5 steps=8200 resting_hr=60
vitalwarden update --where date=2026-01-16 mood=4
vitalwarden run                           # today's brief
vitalwarden run --format html --out brief.html
vitalwarden watch                         # keep brief.md current
vitalwarden snooze ID --days 7
vitalwarden check                         # find mistakes in your data
```

`add`, `update` and `import` validate the whole file before saving and keep a `.bak` copy of the previous version.

## Sample output

All sample data is fictional. This is the real output for 15 January 2026:

```markdown
# vitalwarden brief for 2026-01-15

- This is not medical advice. Talk to a clinician about symptoms or concerns.
- Figures are 7-day averages.
- sleep hours: 6.0
- steps: 4,157
- resting hr: 68
- water litres: 1.4
- mood: 3.0

## Do next

1. **Protect your sleep** `f81b767e` (high)
   Average 6.0 h this week, below 7 h.
2. **Check your resting heart rate** `0265bb6c` (high)
   Average 68, up from your earlier 61. Rest, illness, stress and measurement can all matter; see a clinician if it persists.
3. **Check in with yourself** `c9c4b71f` (medium)
   Mood averaged 3.0, down from 4.0. Consider talking to someone you trust.
4. **Take a walk** `75be6cca` (medium)
   Steps average 4,157, against your earlier 8,300.
5. **Refill your water** `96c9c25e` (low)
   1.4 L a day, against your earlier 2.3 L.
```

## Your data

- `health.csv`: `date`, `sleep_hours`, `steps`, `resting_hr`, `water_litres`, `mood`

See [data format](docs/data-format.md), including recognised column names.

## How it decides

- The last 7 days are compared with the 28 days before them (at least 3 values each).
- Flags: sleep under 7 h, steps or water 25% lower, resting heart rate up 5 or more, mood down 1 or more.
- A reminder appears after more than 2 days without an entry.

Change the numbers in [configuration](docs/configuration.md).

## Documentation

[Getting started](docs/getting-started.md) · [Data format](docs/data-format.md) · [Configuration](docs/configuration.md) · [Daily automation](docs/automation.md) · [AI assistants](docs/mcp.md) · [Privacy](docs/privacy.md)

## Limitations

**Not a medical device and not medical advice.** It cannot diagnose anything. If you feel unwell, see a clinician; in an emergency call your local emergency number. This is an early release (0.2.0) without real-world usage reports yet: [tell us what breaks](https://github.com/TheVaibhavKapoor/vitalwarden/issues).

## Contributing

Ideas and fixes are welcome. Read [CONTRIBUTING](CONTRIBUTING.md). If this helps you, a star helps others find it.

## The Warden family

| Agent | What it does | Try |
|---|---|---|
| [dealwarden](https://github.com/TheVaibhavKapoor/dealwarden) | Turns a CRM export into a short list of deals to follow up, fix or close. | [Playground](https://thevaibhavkapoor.github.io/dealwarden/) |
| [socialwarden](https://github.com/TheVaibhavKapoor/socialwarden) | Turns your post statistics into a short list of where to publish, what dropped and what to try. | [Playground](https://thevaibhavkapoor.github.io/socialwarden/) |
| [lifewarden](https://github.com/TheVaibhavKapoor/lifewarden) | Turns your tasks and habit log into what is overdue, what is neglected and which streak is at risk. | [Playground](https://thevaibhavkapoor.github.io/lifewarden/) |

## License

MIT © 2026 Vaibhav Kapoor
