# Data format

UTF-8 CSV files in your data folder. Dates are `YYYY-MM-DD`; a time after the date is ignored.

## health.csv

| Column | Type | Required | Meaning | Also recognised |
|---|---|---|---|---|
| `date` | date | yes | day of the entry | Day |
| `sleep_hours` | number | no | hours slept (0 to 24) | Sleep, Sleep (hours), Hours Slept |
| `steps` | number | no | steps walked | Step Count, Total Steps |
| `resting_hr` | number | no | resting heart rate | Resting Heart Rate, RHR |
| `water_litres` | number | no | water in litres | Water, Water (L), Water Liters |
| `mood` | number | no | 1 (low) to 5 (great) | Mood Score |

Column names ignore case, spaces and punctuation. Extra columns are kept when you add or update rows.

## Importing

```bash
vitalwarden import export.csv --date-format %d/%m/%Y --map date="My column"
```

Import refuses to overwrite existing rows unless you pass `--append` or `--replace`. A replaced file keeps only the columns above.
