# Use with AI assistants

`vitalwarden mcp` is a Model Context Protocol server over stdio. Install the package first.

## Claude Code

```bash
claude mcp add vitalwarden -- vitalwarden mcp --data /full/path/to/data
```

## Other MCP clients

```json
{"mcpServers": {"vitalwarden": {"command": "vitalwarden", "args": ["mcp", "--data", "/full/path/to/data"]}}}
```

## Tools

| Tool | Changes data | Available |
|---|---|---|
| `get_brief` | no | always |
| `list_rows` | no | always |
| `add_row` | yes | with `--allow-writes` |
| `update_row` | yes, one row | with `--allow-writes` |
| `snooze_action` | yes | with `--allow-writes` |

The server is **read-only by default** and only reads the folder you start it with. Whatever your assistant reads is sent to that assistant's provider under its terms.

Then ask: "How has my week compared with usual?"

## Skill and agent

Copy `skills/vitalwarden` into your skills folder (for Claude Code, `~/.claude/skills/`). The agent in `.claude/agents/vitalwarden.md` is picked up when you work inside this repository.
