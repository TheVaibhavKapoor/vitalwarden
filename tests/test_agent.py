import contextlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from vitalwarden import agent, cli, core, mcp, report, store

TODAY = date(2026, 1, 15)
ADD = 'date=2026-01-16 sleep_hours=7.5 steps=8200 resting_hr=60'
WHERE = 'date=2026-01-16'
CHANGE = 'mood=4'
BAD = 'date=2026-01-17 mood=9'


def words(text):
    import shlex
    return shlex.split(text)


def call(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(args))
    return code, out.getvalue(), err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / "data"
        self.args = ["--data", str(self.dir), "--today", TODAY.isoformat()]
        self.first = self.dir / agent.TABLES[0].file

    def demo(self):
        self.assertEqual(call("demo", *self.args)[0], 0)

    def contents(self):
        return self.first.read_text(encoding="utf-8")


class CommandTests(Base):
    def test_demo_finds_expected_action(self):
        code, out, _ = call("demo", *self.args)
        self.assertEqual(code, 0)
        self.assertIn('Protect your sleep', out)

    def test_demo_never_overwrites(self):
        self.demo()
        before = self.contents()
        self.assertEqual(call("demo", *self.args)[0], 2)
        self.assertEqual(self.contents(), before)

    def test_init_then_run_is_clean(self):
        self.assertEqual(call("init", *self.args)[0], 0)
        self.assertEqual(call("check", *self.args)[0], 0)
        self.assertEqual(call("run", *self.args)[0], 0)
        self.assertIn("nothing changed", call("init", *self.args)[1])

    def test_add_and_update(self):
        call("init", *self.args)
        self.assertEqual(call("add", *self.args, *words(ADD))[0], 0)
        code, _, err = call("update", *self.args, "--where", *words(WHERE), *words(CHANGE))
        self.assertEqual(code, 0, err)
        row = core.read_table(self.dir, agent.TABLES[0])[0]
        key, value = words(CHANGE)[0].split("=", 1)
        self.assertEqual(row[key], value)
        self.assertTrue(self.first.with_name(self.first.name + ".bak").exists())

    def test_invalid_add_leaves_file_unchanged(self):
        self.demo()
        before = self.contents()
        values = words(ADD) + words(BAD)
        code, _, err = call("add", *self.args, *values)
        self.assertEqual(code, 2, err)
        self.assertEqual(self.contents(), before)
        self.assertEqual(call("add", *self.args, "nonsense=1")[0], 2)
        self.assertEqual(call("add", *self.args, "novalue")[0], 2)

    def test_update_needs_a_match(self):
        self.demo()
        code, _, err = call("update", *self.args, "--where", f"{agent.TABLES[0].names[0]}=nothing-here", *words(CHANGE))
        self.assertEqual(code, 2)
        self.assertIn("no row matches", err)

    def test_import_recognises_export_columns(self):
        source = self.dir.parent / "export.csv"
        source.write_text('Day,Sleep,Step Count,RHR\n2026-01-01,7,5000,60\n', encoding="utf-8")
        code, _, err = call("import", str(source), *self.args)
        self.assertEqual(code, 0, err)
        self.assertEqual(len(core.read_table(self.dir, agent.TABLES[0])), 1)
        self.assertEqual(call("import", str(source), *self.args)[0], 2)
        self.assertEqual(call("import", str(source), "--replace", *self.args)[0], 0)

    def test_import_date_format_and_missing_columns(self):
        field = next(f for f in agent.TABLES[0].fields if f.kind == "date")
        names = agent.TABLES[0].names
        values = {"stage": "lead", "platform": "x", "deal": "A", "task": "A"}
        row = ["05/01/2026" if n == field.name else values.get(n, "") for n in names]
        source = self.dir.parent / "dated.csv"
        core.write_csv(source, names, [row])
        self.assertEqual(call("import", str(source), *self.args)[0], 2)
        code, _, err = call("import", str(source), "--date-format", "%d/%m/%Y", *self.args)
        self.assertEqual(code, 0, err)
        self.assertEqual(core.read_table(self.dir, agent.TABLES[0])[0][field.name], "2026-01-05")
        source.write_text("unrelated\n1\n", encoding="utf-8")
        self.assertEqual(call("import", str(source), "--replace", *self.args)[0], 2)

    def test_missing_file_fails_clearly(self):
        code, _, err = call("run", *self.args)
        self.assertEqual(code, 2)
        self.assertIn("not found", err)

    def test_snooze_and_unsnooze(self):
        self.demo()
        target = store.analyse(self.dir, TODAY)[1][0]
        self.assertEqual(call("snooze", target.id, *self.args, "--days", "2")[0], 0)
        self.assertNotIn(target.id, report.build(self.dir, TODAY))
        self.assertEqual(call("unsnooze", target.id, *self.args)[0], 0)
        self.assertIn(target.id, report.build(self.dir, TODAY))
        self.assertEqual(call("snooze", "nope", *self.args)[0], 2)

    def test_damaged_state_is_reported(self):
        self.demo()
        (self.dir / ".state.json").write_text("{broken", encoding="utf-8")
        code, _, err = call("run", *self.args)
        self.assertEqual(code, 2)
        self.assertIn("damaged", err)

    def test_settings(self):
        self.demo()
        config = self.dir / "config.json"
        key = next(iter(agent.DEFAULTS))
        config.write_text(json.dumps({"thresholds": {key: 1}}), encoding="utf-8")
        self.assertEqual(call("run", *self.args)[0], 0)
        for bad in ({"thresholds": {"nope": 1}}, {"thresholds": {key: -1}}, {"other": 1}):
            config.write_text(json.dumps(bad), encoding="utf-8")
            self.assertEqual(call("run", *self.args)[0], 2, bad)

    def test_json_and_html_outputs(self):
        self.demo()
        data = json.loads(report.build(self.dir, TODAY, "json"))
        self.assertEqual(data["agent"], agent.NAME)
        self.assertTrue(data["actions"])
        self.assertIn("<!doctype html>", report.build(self.dir, TODAY, "html"))

    def test_html_escapes_data(self):
        text = report.dashboard(TODAY, ["<script>x</script>"], [core.Action(1, "<img src=x>", "<b>")], 0,
                                [("<t>", [("<l>", 1.0)])])
        for raw in ("<script>", "<img", "<t>", "<l>"):
            self.assertNotIn(raw, text)


class ServerTests(Base):
    def send(self, messages, writable=False):
        source = io.StringIO("".join(m if isinstance(m, str) else json.dumps(m) + "\n" for m in messages))
        sink = io.StringIO()
        mcp.serve(self.dir, writable, TODAY, source, sink)
        return [json.loads(line) for line in sink.getvalue().splitlines()]

    def request(self, method, params=None, number=1):
        return {"jsonrpc": "2.0", "id": number, "method": method, "params": params or {}}

    def tool(self, name, arguments, writable=False):
        return self.send([self.request("tools/call", {"name": name, "arguments": arguments})], writable)[0]["result"]

    def test_handshake_and_errors(self):
        self.demo()
        replies = self.send([self.request("initialize", {"protocolVersion": "2024-11-05"}),
                             {"jsonrpc": "2.0", "method": "notifications/initialized"},
                             "not json\n", self.request("nope", number=2), "[1]\n"])
        self.assertEqual(replies[0]["result"]["protocolVersion"], "2024-11-05")
        self.assertEqual([r["error"]["code"] for r in replies[1:]], [-32700, -32601, -32600])

    def test_read_only_by_default(self):
        self.demo()
        listed = self.send([self.request("tools/list")])[0]["result"]["tools"]
        self.assertEqual([t["name"] for t in listed], ["get_brief", "list_rows"])
        before = self.contents()
        result = self.tool("add_row", {"file": agent.TABLES[0].file, "values": {}})
        self.assertTrue(result["isError"])
        self.assertEqual(self.contents(), before)

    def test_read_and_write_tools(self):
        self.demo()
        self.assertFalse(self.tool("get_brief", {})["isError"])
        self.assertFalse(self.tool("list_rows", {"file": agent.TABLES[0].file, "limit": 2})["isError"])
        self.assertTrue(self.tool("list_rows", {"file": "../secret"})["isError"])
        self.assertTrue(self.tool("list_rows", {"file": agent.TABLES[0].file, "limit": "x"})["isError"])
        odd = self.tool("add_row", {"file": agent.TABLES[0].file, "values": {"x": None}}, writable=True)
        self.assertTrue(odd["isError"])
        values = dict(w.split("=", 1) for w in words(ADD))
        result = self.tool("add_row", {"file": agent.TABLES[0].file, "values": values}, writable=True)
        self.assertFalse(result["isError"], result)


if __name__ == "__main__":
    unittest.main()
