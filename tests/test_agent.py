import contextlib
import io
import tempfile
import unittest
from datetime import date
from pathlib import Path

from vitalwarden import agent, cli, core

TODAY = date(2026, 1, 15)


def call(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(args))
    return code, out.getvalue(), err.getvalue()


class AgentTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.args = ["--data", str(self.dir), "--today", TODAY.isoformat()]

    def tearDown(self):
        self.tmp.cleanup()

    def test_demo_finds_expected_actions(self):
        code, out, _ = call("demo", *self.args)
        self.assertEqual(code, 0)
        for title in ("Protect your sleep", "Take a walk"):
            self.assertIn(title, out)

    def test_demo_never_overwrites(self):
        (self.dir / agent.FILES[0]).write_text("keep me", encoding="utf-8")
        code, _, err = call("demo", *self.args)
        self.assertEqual(code, 2)
        self.assertIn("not overwriting", err)
        self.assertEqual((self.dir / agent.FILES[0]).read_text(encoding="utf-8"), "keep me")

    def test_missing_file_and_columns_fail_clearly(self):
        code, _, err = call("run", *self.args)
        self.assertEqual(code, 2)
        self.assertIn("not found", err)
        for name in agent.FILES:
            (self.dir / name).write_text("wrong\n1\n", encoding="utf-8")
        code, _, err = call("run", *self.args)
        self.assertEqual(code, 2)
        self.assertIn("missing column", err)

    def test_snooze_hides_then_expires(self):
        call("demo", *self.args)
        _, actions = agent.analyse(self.dir, TODAY)
        target = actions[0]
        self.assertEqual(call("snooze", target.id, *self.args, "--days", "2")[0], 0)
        self.assertNotIn(target.id, cli.build_brief(self.dir, TODAY))
        self.assertEqual(core.load_done(self.dir, date(2026, 1, 17)), set())

    def test_unknown_snooze_id_and_damaged_state(self):
        call("demo", *self.args)
        self.assertEqual(call("snooze", "nope", *self.args)[0], 2)
        (self.dir / ".state.json").write_text("{broken", encoding="utf-8")
        code, _, err = call("run", *self.args)
        self.assertEqual(code, 2)
        self.assertIn("damaged", err)

    def test_bad_value_names_the_line(self):
        call("demo", *self.args)
        path = self.dir / agent.FILES[-1]
        lines = path.read_text(encoding="utf-8").splitlines()
        lines[1] = ",".join("bad" for _ in lines[0].split(","))
        path.write_text("\n".join(lines), encoding="utf-8")
        code, _, err = call("run", *self.args)
        self.assertEqual(code, 2)
        self.assertIn("line 2", err)


if __name__ == "__main__":
    unittest.main()
