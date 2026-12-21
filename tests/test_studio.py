import json
import os
import re
import subprocess
import unittest
from unittest import mock

from test_team import AppCase, ROOT, check_setup, cleanup, git, install, precheck, usage
import card
import privacy


class Upgrade(AppCase):
    def test_invalid_manifests_report_fix(self):
        for content in ("{", "{}", '{"version":"1","app_files":{"../other":"abc"}}'):
            self.put(install.MANIFEST, content)
            self.assertEqual(list(check_setup.team_files(self.app))[0][0], "FIX")

    def test_broken_rules_stop_even_a_fresh_install_before_writes(self):
        self.put("AGENTS.md", install.BEGIN)
        for check in (True, False):
            with self.assertRaises(SystemExit):
                install.install(self.app, check, fresh=True)
            self.assertEqual({p.name for p in self.app.iterdir()}, {".git", "AGENTS.md"})

    def test_preview_matches_install_and_does_not_copy_dependencies(self):
        preview = install.install(self.app, check=True, fresh=True)
        self.assertEqual(preview, install.install(self.app, fresh=True))
        self.assertEqual(preview["added"].count("AGENTS.md"), 1)
        self.assertIn(".env.example", preview["added"])
        self.assertFalse({"env.txt", "gitignore.txt", "gitattributes.txt"} & set(preview["added"]))
        self.assertIn(b"\r\n", (self.app / ".team/run.cmd").read_bytes())
        self.assertFalse(any(install.install(self.app, fresh=True).values()))

    def test_manifest_cannot_retire_an_unrelated_file(self):
        mine = self.put("src/mine.ts")
        self.put(install.MANIFEST, json.dumps({install.KEY: {"src/mine.ts": install.digest("x")}}))
        with self.assertRaises(SystemExit):
            install.install(self.app)
        self.assertTrue(mine.exists())
        self.assertFalse((self.app / ".team/lead.md").exists())

    def test_redirected_folder_stops_install(self):
        outside = self.app.parent / "outside"
        outside.mkdir()
        link = self.app / ".agents"
        if os.name == "nt":
            subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                            "New-Item -ItemType Junction -Path .agents -Target ../outside"],
                           cwd=self.app, check=True, capture_output=True)
        else:
            link.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(SystemExit):
            install.install(self.app)
        self.assertFalse(list(outside.iterdir()))
        self.assertFalse((self.app / ".team").exists())

    def test_cleanup_stops_when_git_cannot_check(self):
        item = self.put("old.log", days_old=30)
        with mock.patch.object(subprocess, "run", return_value=mock.Mock(returncode=1)), \
                self.assertRaises(SystemExit):
            cleanup.remove(self.app, ["logs"])
        self.assertTrue(item.exists())

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_launcher_preserves_script_failure(self):
        run = subprocess.run([str(ROOT / "team/run.cmd"), "../install.py"], capture_output=True)
        self.assertEqual(run.returncode, 2)

    def test_setup_check_reads_the_rules_both_ais_get(self):
        found = lambda: [text for _, text in check_setup.rules(self.app)]
        self.assertEqual(len(found()), 2)
        install.install(self.app)
        self.assertEqual(found(), [])
        self.put("CLAUDE.md", "@AGENTS.md\n" + "x" * 50_000)
        self.assertIn("saves a lot of usage", found()[0])

    def test_setup_check_catches_public_plans_and_a_missing_licence(self):
        git(self.app, "remote", "add", "origin", "https://github.com/sample/kitchen.git")
        self.put(".github/workflows/own.yml", "runs-on: [self-hosted]")
        seen = {"plans": "PUBLIC"}

        def gh(root, *args, text=None):
            if args[:2] == ("issue", "list"):
                return "[]"
            return json.dumps({"visibility": seen["plans"] if "sample/app-plans" in args else "PUBLIC", "licenseInfo": None})

        with mock.patch.object(check_setup.board, "gh", gh), mock.patch.object(check_setup.keys, "fetch", return_value=None):
            found = " ".join(f"{kind} {text}." for kind, text in check_setup.github(self.app))
            for words in ("FIX Public without a LICENSE", "FIX own.yml runs", "FIX Plans repo sample/app-plans is public", "LOOK kitchen has no board", "no keys.md"):
                self.assertIn(words, found)
            seen["plans"] = "PRIVATE"
            self.put("LICENSE")
            found = " ".join(f"{kind} {text}." for kind, text in check_setup.github(self.app))
            self.assertIn("OK Public, with a licence", found)
            self.assertIn("OK Plans repo sample/app-plans is private", found)

    def test_skills_match_both_providers(self):
        files = install.build()
        for name in ("team-feature", "team-launch"):
            path = f"skills/{name}/SKILL.md"
            self.assertEqual(files[".agents/" + path], files[".claude/" + path])


    def test_every_skill_is_installed_well_and_gets_used(self):
        files = install.build()
        names = {path.parent.name for path in (ROOT / "team/skills").glob("*/SKILL.md")}
        block = (ROOT / "team/shared/agents-block.md").read_text(encoding="utf-8")
        for name in names:
            text = files[f".claude/skills/{name}/SKILL.md"]
            self.assertEqual(text, files[f".agents/skills/{name}/SKILL.md"])
            self.assertRegex(text, rf"\A---\nname: {name}\ndescription: .{{40,}}\n---\n")
            if name != "team":  # the Lead's own start, which lead.md already covers
                self.assertIn(f"`{name}`", block)
        for rel, text in files.items():  # no page points to a skill that isn't there
            if rel.endswith((".md", ".toml")) and isinstance(text, str):
                self.assertLessEqual(set(re.findall(r"`(team-[\w-]+)`", text)), names, rel)


class Handoff(AppCase):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(privacy, "words", return_value=["Sample Person"])
        patch.start()
        self.addCleanup(patch.stop)
        self.put("notes/home.md")
        self.save("start")
        git(self.app, "switch", "-c", "job")
        self.data = dict(card.TEMPLATE, role="product-designer", goal="Prove a risky route",
                         branch="job", base=self.head(), folders=["docs"], read=["notes/home.md"],
                         exclude="New map", checks=[dict(expect=goal, result="PASS", proof="docs/test.md")
                                                    for goal in ("Choice", "Loss", "Retry")])
        self.put("docs/test.md")
        self.save("route")
        self.data["commit"] = self.head()

    def head(self):
        return cleanup.git(self.app, "rev-parse", "HEAD").strip()

    def save(self, message):
        git(self.app, "add", "-A")
        git(self.app, "commit", "-m", message)

    def test_card_and_evidence(self):
        self.assertIn("3. Retry", card.render(self.data))
        self.assertIn("SKILLS: none", card.render(self.data))
        self.assertIn("\nJOB: #12\n", card.render(dict(self.data, job="#12")))
        self.assertIn("SKILLS: team-scale\n", card.render(dict(self.data, skills=["team-scale"])))
        old = {key: value for key, value in self.data.items() if key not in ("job", "skills")}
        self.assertIn("SKILLS: none", card.render(old))
        self.assertEqual([], card.verify(self.app, self.data))
        for change in ({"role": "ghost"}, {"skills": ["ghost"]}, {"skills": "brief"}, {"folders": ["../bad"]}, {"checks": []},
                       {"goal": "word " * 260}, {"base": "main"}):
            with self.assertRaises(ValueError):
                card.render(dict(self.data, **change))
        for change in ({"branch": "other"}, {"commit": self.data["base"]}):
            with self.assertRaises(ValueError):
                card.verify(self.app, dict(self.data, **change))
        for change in ({"result": "NOT TESTED"}, {"proof": " "}):
            self.data["checks"][0].update(result="PASS", proof="docs/test.md")
            self.data["checks"][0].update(change)
            with self.assertRaises(ValueError):
                card.verify(self.app, self.data)

    def test_moving_an_out_of_scope_file_fails(self):
        git(self.app, "mv", "notes/home.md", "docs/home.md")
        self.save("move")
        self.data["commit"] = self.head()
        self.assertIn("outside", card.verify(self.app, self.data)[0][1])


class Review(unittest.TestCase):
    head = "abc1234" + "0" * 33

    def test_large_requires_distinct_reviewers(self):
        for pair in ("tester A and reviewer C", "tester B and reviewer b", "B + C"):
            line = f"CHECK: large | built by A | checked by {pair} | PASS | abc1234"
            self.assertEqual(precheck.signed_off(line, self.head)[0][0], "FAIL")

    def test_bad_last_line_cannot_reuse_an_old_pass(self):
        for tail in ("CHECK: SEND BACK", precheck.EXAMPLE + "xyz"):
            self.assertEqual(precheck.signed_off(precheck.EXAMPLE + "\n" + tail, self.head)[0][0], "FAIL")

    def test_only_team_signoffs_and_all_pages(self):
        first = {"body": precheck.EXAMPLE, "author_association": "OWNER", "head": {"sha": self.head}}
        reject = {"body": precheck.EXAMPLE.replace("PASS", "SEND BACK"), "author_association": "COLLABORATOR"}
        outsider = {"body": precheck.EXAMPLE, "author_association": "NONE"}
        responses = [mock.Mock(returncode=0, stdout=json.dumps(v)) for v in (first, [first] * 100, [reject, outsider])]
        with mock.patch.object(subprocess, "run", side_effect=responses), mock.patch.object(precheck, "ours", return_value=None):
            self.assertIn("SEND BACK", precheck.signed_off(*precheck.pull_request(ROOT, 1)[:2])[0][1])

    def test_usage_prefers_measured_time(self):
        def sample(time, used):
            return json.dumps({"timestamp": time, "payload": {"rate_limits": {"primary": {
                "used_percent": used, "window_minutes": 300, "resets_in_seconds": 60}}}})

        lines = [sample("2026-01-01T00:01:00Z", 45), sample("2026-01-01T00:00:00Z", 10)]
        stamp, windows = usage.read_limits(lines, 0, (None, {}))
        self.assertEqual(windows[300], (45, stamp + 60))
        self.assertIn("unknown", next(usage.describe(windows, stamp + 61)))
