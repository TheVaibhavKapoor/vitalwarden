# Daily automation

`vitalwarden watch` rewrites the brief while it runs. To create one every morning instead, use your system's scheduler. Replace the folder paths with yours.

## Windows

```powershell
schtasks /Create /SC DAILY /ST 08:00 /TN vitalwarden /TR "cmd /c cd /d C:\path\to\folder && vitalwarden run --format html --out brief.html"
```

## macOS and Linux (cron)

```bash
0 8 * * * cd /path/to/folder && vitalwarden run --format html --out brief.html
```

If the scheduler cannot find the command, use its full path. Do not run this in a public repository: the brief contains your data.
