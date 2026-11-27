# Getting started

You need Python 3.10 or newer and git.

```bash
git clone https://github.com/TheVaibhavKapoor/vitalwarden.git
cd vitalwarden
pip install .
vitalwarden demo
```

Then use your own data:

```bash
vitalwarden init
vitalwarden add date=2026-01-16 sleep_hours=7.5 steps=8200 resting_hr=60
vitalwarden run
```

If the `vitalwarden` command is not found, use `python -m vitalwarden` instead.

No install? [Use the playground](https://thevaibhavkapoor.github.io/vitalwarden/).
