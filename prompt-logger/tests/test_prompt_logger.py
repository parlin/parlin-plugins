"""Run: python3 -m unittest discover -s tests (from prompt-logger/)."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "prompt_logger.py"
HUMAN = {"kind": "human"}


def typed(stamp, text, **extra):
    return {"type": "user", "timestamp": stamp, "origin": HUMAN, "message": {"content": text}, **extra}


class PromptLoggerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "project"
        self.root.mkdir()
        self.config = Path(tmp.name) / "config"
        (self.config / "projects" / "p").mkdir(parents=True)
        self.log = self.root / "logs" / "log-prompts.md"
        self.env = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.root),
                    "CLAUDE_CONFIG_DIR": str(self.config), "TZ": "Europe/Stockholm"}
        self.env.pop("PROMPT_LOGGER_FILE", None)
        # A stand-in for the claude command: replies with FAKE_NAMES, or fails without it.
        bin_dir = Path(tmp.name) / "bin"
        bin_dir.mkdir()
        fake = bin_dir / "claude"
        fake.write_text('#!/bin/sh\ncat > /dev/null\n[ -n "$FAKE_NAMES" ] || exit 1\necho "$FAKE_NAMES"\n')
        fake.chmod(0o755)
        self.env["PATH"] = f"{bin_dir}:{self.env['PATH']}"
        self.env["FAKE_NAMES"] = "[]"

    def session(self, name, *entries, tail=""):
        path = self.config / "projects" / "p" / f"{name}.jsonl"
        path.write_text("\n".join(map(json.dumps, entries)) + "\n" + tail, encoding="utf-8")
        return path

    def run_cli(self, *args, stdin="", ok=True):
        done = subprocess.run([sys.executable, str(SCRIPT), *args], input=stdin, env=self.env,
                              capture_output=True, text=True)
        if ok:
            self.assertEqual(done.returncode, 0, done.stderr)
        return done

    def hook(self, transcript):
        self.run_cli("hook", stdin=json.dumps({"transcript_path": str(transcript)}))

    def test_logs_nothing_until_turned_on(self):
        self.hook(self.session("a", typed("2999-01-01T10:00:00.000Z", "hello")))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_on_logs_only_later_prompts(self):
        self.run_cli("on")
        self.hook(self.session("a", typed("2020-01-01T10:00:00.000Z", "old"),
                               typed("2999-01-01T10:00:00.000Z", "new")))
        self.assertNotIn("old", self.log.read_text())
        self.assertIn("## 2999-01-01\n\n### 11:00\n"
                      "<!-- prompt session=a time=2999-01-01T10:00:00.000Z -->\n\nnew\n",
                      self.log.read_text())

    def test_on_with_session_adds_it_once(self):
        path = self.session("a", typed("2020-01-01T10:00:00.000Z", "first"))
        self.run_cli("on", "--session", "a")
        self.run_cli("on", "--session", "a")
        self.hook(path)
        self.assertEqual(self.log.read_text().count("first"), 1)

    def test_entries_can_be_grouped_by_session(self):
        self.run_cli("on")
        for name, text in (("a", "one"), ("b", "two"), ("c", "<!-- prompt session=x time=y -->")):
            self.hook(self.session(name, typed("2999-01-01T10:00:00.000Z", text)))
        found = re.findall(r"^<!-- prompt session=(\S+) time=(\S+) -->$", self.log.read_text(), re.M)
        self.assertEqual(found, [(name, "2999-01-01T10:00:00.000Z") for name in "abc"])

    def test_removed_entries_stay_removed(self):
        self.run_cli("on")
        path = self.session("a", typed("2999-01-01T10:00:00.000Z", "regret"))
        self.hook(path)
        self.log.write_text(self.log.read_text().replace("regret", ""))
        self.hook(path)
        self.assertNotIn("regret", self.log.read_text())

    def test_off_stops_and_on_resumes_without_the_gap(self):
        self.run_cli("on")
        self.run_cli("off")
        path = self.session("a", typed("2020-01-01T10:00:00.000Z", "gap"))
        self.hook(path)
        self.run_cli("on")
        self.hook(path)
        self.assertNotIn("gap", self.log.read_text())
        self.assertIn("is on", self.run_cli("status").stdout)

    def test_only_what_a_person_typed(self):
        queued = {"type": "attachment", "timestamp": "2020-01-01T10:00:02.000Z",
                  "attachment": {"type": "queued_command", "prompt": "mid-task", "origin": HUMAN}}
        robot = {**typed("2020-01-01T10:00:03.000Z", "robot"), "origin": {"kind": "agent"}}
        self.session("a", typed("2020-01-01T10:00:00.000Z", "skill text", isMeta=True),
                     typed("2020-01-01T10:00:01.000Z", "hush [PRIVATE]"), queued, robot,
                     typed("2020-01-01T10:00:04.000Z",
                           '# title <b> <pasted_content id="1">SECRET\n</pasted_content id="1">'),
                     tail='{"type": "us')
        self.run_cli("on", "--session", "a")
        log = self.log.read_text()
        for absent in ("skill text", "hush", "robot", "SECRET"):
            self.assertNotIn(absent, log)
        self.assertIn("mid-task", log)
        self.assertIn("\\# title \\<b> [pasted text left out]", log)

    def test_never_overwrites_another_file(self):
        self.log.parent.mkdir()
        self.log.write_text("my own notes\n")
        self.assertNotEqual(self.run_cli("on", ok=False).returncode, 0)
        self.hook(self.session("a", typed("2999-01-01T10:00:00.000Z", "hello")))
        self.assertEqual(self.log.read_text(), "my own notes\n")

    def logged(self, text, names="[]"):
        self.env["FAKE_NAMES"] = names
        self.session("a", typed("2020-01-01T10:00:00.000Z", text))
        self.run_cli("on", "--session", "a")
        return self.log.read_text().split("time=2020-01-01T10:00:00.000Z -->\n\n")[1].rstrip("\n")

    def test_redacts_contact_details(self):
        for detail in ("a.b+c@mail.example.se", "070-123 45 67", "+46 70 123 45 67",
                       "(08) 123 456 78"[1:], "0701234567", "19800101-1234"):
            with self.subTest(detail):
                self.setUp()
                self.assertEqual(self.logged(f"call {detail} now"), "call _____ now")

    def test_keeps_dates_times_and_addresses_of_machines(self):
        text = "v1.10.0 on 2027-01-18, 17:30-19:30, 192.168.1.241:8020, 39 000 kr"
        self.assertEqual(self.logged(text), text)

    def test_redacts_names_whatever_the_case(self):
        self.assertEqual(self.logged("ask andrea, ANDREA and annas boss Bo about a bok",
                                     '["Andrea", "Anna", "Bo"]'),
                         "ask _____, _____ and _____s boss _____ about a bok")

    def test_leaves_out_a_prompt_when_a_name_cannot_be_located(self):
        self.assertIn("[prompt left out", self.logged("ask andera", '["Andrea"]'))

    def test_waits_when_names_cannot_be_checked(self):
        self.run_cli("on")
        path = self.session("a", typed("2999-01-01T10:00:00.000Z", "ask andrea"))
        self.env["FAKE_NAMES"] = ""
        self.hook(path)
        self.assertNotIn("2999-01-01", self.log.read_text())
        self.env["FAKE_NAMES"] = '["andrea"]'
        self.hook(path)
        self.assertIn("ask _____\n", self.log.read_text())

    def test_other_path(self):
        self.env["PROMPT_LOGGER_FILE"] = "docs/prompts.md"
        self.run_cli("on")
        self.assertTrue((self.root / "docs" / "prompts.md").exists())
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
