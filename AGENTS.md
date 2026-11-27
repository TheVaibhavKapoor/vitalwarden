# Guide for coding agents

- Python 3.10+, standard library only. Do not add runtime dependencies.
- `vitalwarden/agent.py`: columns, thresholds, rules, charts and sample data (the domain logic).
- `vitalwarden/core.py` reading and validation; `store.py` writes; `report.py` output; `cli.py` commands; `mcp.py` tool server.
- `playground/` is the web page. It loads the package itself, so rules exist in one place.
- Test: `python -m unittest discover -s tests`. Add a failing test before a fix.
- No network calls in the package. Use fictional data only. Never weaken the read-only default of the tool server.
