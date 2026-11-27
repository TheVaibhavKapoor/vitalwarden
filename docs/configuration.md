# Configuration

Create `config.json` in your data folder to change any threshold:

```json
{"thresholds": {"sleep_hours_min": 7, "drop_percent": 25}}
```

| Threshold | Default |
|---|---|
| `sleep_hours_min` | 7 |
| `drop_percent` | 25 |
| `heart_rate_rise` | 5 |
| `mood_drop` | 1 |
| `log_gap_days` | 2 |

Unknown names and negative values are rejected.
