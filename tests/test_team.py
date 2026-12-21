"""Checks that the team files are whole, and that install and clean-up can't lose work."""
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "team")]
import ask_local  # noqa: E402
import check_setup  # noqa: E402
import cleanup  # noqa: E402
import install  # noqa: E402
import precheck  # noqa: E402
import privacy as precheck_privacy  # noqa: E402
import usage  # noqa: E402


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                   check=True, capture_output=True)


class AppCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = Path(temp.name).resolve() / "app"
        self.app.mkdir()
        git(self.app, "init", "-b", "main")

    def put(self, rel, text="x", days_old=0):
        path = self.app / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        if days_old:
            then = time.time() - days_old * 86400
            os.utime(path, (then, then))
        return path


class Files(unittest.TestCase):
    def test_every_role_has_a_file_and_back(self):
        roster = json.loads((ROOT / "team/roster.json").read_text(encoding="utf-8"))
        names = {r["name"] for r in roster["roles"]}
        self.assertEqual(names, {p.stem for p in (ROOT / "team/roles").glob("*.md")})
        for role in roster["roles"]:
            self.assertIn(role["level"], roster["levels"])
            self.assertIn(role["first"], install.FIRST)
            self.assertTrue(role["why"])

    def test_links_to_team_files_exist(self):
        files = install.build()
        for rel, text in files.items():
            for link in re.findall(r"\.team/[\w./-]+\.(?:md|py|cmd)", text):
                self.assertIn(link, files, f"{rel} points at {link}")

    def test_lead_knows_every_role(self):
        lead = (ROOT / "team/shared/lead.md").read_text(encoding="utf-8")
        for path in (ROOT / "team/roles").glob("*.md"):
            self.assertIn(f"| {path.stem} |", lead)

    def test_codex_files_parse(self):
        try:
            import tomllib
        except ImportError:
            self.skipTest("needs Python 3.11")
        for rel, text in install.build().items():
            if rel.endswith(".toml"):
                data = tomllib.loads(text)
                self.assertTrue(data["name"] and data["description"] and data["developer_instructions"])

    def test_word_book_rows_are_whole(self):
        for line in (ROOT / "team/shared/word-book.md").read_text(encoding="utf-8").splitlines():
            if line.startswith("|"):
                self.assertEqual(line.count("|"), 4, line)

    def test_tables_are_whole(self):
        for path in [*(ROOT / "team").rglob("*.md"), *(ROOT / "starter").rglob("*.md"), ROOT / "README.md"]:
            width = None
            for line in path.read_text(encoding="utf-8").splitlines():
                width = (width or line.count("|")) if line.startswith("|") else None
                if width:
                    self.assertEqual(line.count("|"), width, f"{path.name}: {line}")

    def test_nothing_from_the_game_team_is_left(self):
        game = re.compile(r"\b(?:game|unreal|blender|metahuman|netplay|art-check|\.uasset)\b", re.I)
        fine = re.compile(r"game[- ]team|game's installer|Unreal is (?:open|closed)|makes?\s*\n?\s*games|unrealeditor|Is Unreal using", re.I)
        for rel, text in install.build().items():
            for line in text.splitlines():
                self.assertFalse(game.search(fine.sub("", line)), f"{rel}: {line}")


class Install(AppCase):
    def test_install_twice_changes_nothing_the_second_time(self):
        self.assertTrue(install.install(self.app)["added"])
        self.assertFalse(any(install.install(self.app).values()))

    def test_check_changes_nothing(self):
        install.install(self.app, check=True)
        self.assertEqual([p.name for p in self.app.iterdir()], [".git"])

    def test_keeps_every_word_of_the_apps_own_rules(self):
        self.put("AGENTS.md", "# Rules\nmine\n")
        self.put("CLAUDE.md", "mine")
        install.install(self.app)
        self.assertTrue((self.app / "AGENTS.md").read_text(encoding="utf-8").startswith("# Rules\nmine\n"))
        claude = (self.app / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertTrue(claude.startswith("mine\n"))
        self.assertIn("\n@AGENTS.md\n", claude)
        self.assertFalse(any(install.install(self.app).values()))

    def test_a_claude_file_that_already_points_there_stays_the_same(self):
        for text in "@AGENTS.md\n", "Mine\n\n@AGENTS.md\nmore\n", "@./AGENTS.md":
            self.put("CLAUDE.md", text)
            self.assertNotIn("CLAUDE.md", install.install(self.app)["updated"])
            self.assertEqual((self.app / "CLAUDE.md").read_text(encoding="utf-8"), text)

    def test_rules_with_windows_line_endings_keep_them(self):
        (self.app / "CLAUDE.md").write_bytes(b"one\r\ntwo\r\nthree\r\n")
        install.install(self.app)
        data = (self.app / "CLAUDE.md").read_bytes()
        self.assertTrue(data.startswith(b"one\r\ntwo\r\nthree\r\n"))
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertFalse(any(install.install(self.app).values()))

    def test_one_project_gets_one_team(self):
        for name, text in (("AGENTS.md", f"mine\n{install.OTHER}\n"), (install.MANIFEST, '{"version": "1.9.0", "files": {}}')):
            path = self.put(name, text)
            for check in True, False:
                with self.assertRaises(SystemExit) as stop:
                    install.install(self.app, check)
                self.assertIn("never both", str(stop.exception))
            self.assertEqual(path.read_text(encoding="utf-8"), text)
            path.unlink()
        self.assertFalse((self.app / ".claude").exists())

    def test_the_game_teams_installer_cannot_take_these_files_for_its_own(self):
        install.install(self.app)
        self.assertNotIn("files", json.loads((self.app / install.MANIFEST).read_text(encoding="utf-8")))

    def test_apps_own_skill_wins_on_both_sides(self):
        self.put(".claude/skills/brief/SKILL.md", "mine")
        result = install.install(self.app)
        self.assertIn(".claude/skills/brief/SKILL.md", result["kept"])
        self.assertEqual((self.app / ".claude/skills/brief/SKILL.md").read_text(encoding="utf-8"), "mine")
        self.assertFalse((self.app / ".agents/skills/brief").exists())

    def test_a_rule_added_inside_the_teams_part_is_not_lost(self):
        install.install(self.app)
        for name in "AGENTS.md", "CLAUDE.md":
            path = self.app / name
            before = path.read_text(encoding="utf-8")
            if install.END not in before:
                continue
            path.write_text(before.replace(install.END, "- never delete photos\n" + install.END), encoding="utf-8")
            for check in True, False:
                with self.assertRaises(SystemExit) as stop:
                    install.install(self.app, check)
                self.assertIn("so they stay", str(stop.exception))
            self.assertIn("never delete photos", path.read_text(encoding="utf-8"))
            path.write_text(before, encoding="utf-8")
        with mock.patch.object(install, "agents_md", lambda text: install.marked(text, "AGENTS.md", "newer")):
            self.assertEqual(install.install(self.app)["updated"], ["AGENTS.md"])
        self.assertIn("newer", (self.app / "AGENTS.md").read_text(encoding="utf-8"))

    def test_the_apps_own_file_stays_its_own_even_when_it_says_the_same(self):
        self.put(".claude/agents/tester.md", install.build()[".claude/agents/tester.md"])
        install.install(self.app)
        newer = dict(install.build())
        newer[".claude/agents/tester.md"] += "new"
        with mock.patch.object(install, "build", return_value=newer):
            self.assertEqual(install.install(self.app)["kept"], [".claude/agents/tester.md"])
        del newer[".claude/agents/tester.md"]
        with mock.patch.object(install, "build", return_value=newer):
            install.install(self.app)
        self.assertTrue((self.app / ".claude/agents/tester.md").exists())

    def test_nothing_to_do_writes_nothing_and_a_new_version_shows(self):
        install.install(self.app)
        path = self.app / install.MANIFEST
        os.utime(path, (1, 1))
        install.install(self.app)
        self.assertEqual(path.stat().st_mtime, 1)
        self.put(install.MANIFEST, path.read_text(encoding="utf-8").replace('"version": "', '"version": "0.0.'))
        for check in True, False:
            self.assertEqual(install.install(self.app, check)["updated"], [install.MANIFEST])
        self.assertFalse(any(install.install(self.app).values()))

    def test_edited_team_file_is_kept_and_untouched_one_updates(self):
        install.install(self.app)
        self.put(".team/rules.md", "edited")
        newer = dict(install.build())
        newer[".team/rules.md"] += "new"
        newer[".team/lead.md"] += "new"
        with mock.patch.object(install, "build", return_value=newer):
            result = install.install(self.app)
            again = install.install(self.app)
        self.assertEqual(result["updated"], [".team/lead.md"])
        self.assertEqual(result["kept"], [".team/rules.md"])
        self.assertEqual(again["kept"], [".team/rules.md"])
        self.assertEqual((self.app / ".team/rules.md").read_text(encoding="utf-8"), "edited")

    def test_windows_line_endings_are_not_an_edit(self):
        install.install(self.app)
        path = self.app / ".team/lead.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertFalse(any(install.install(self.app).values()))

    def test_seeds_belong_to_the_app(self):
        install.install(self.app)
        for rel in install.SEEDS:
            self.put(rel, "changed")
        self.assertFalse(any(install.install(self.app).values()))

    def test_dropped_file_goes_unless_edited(self):
        install.install(self.app)
        self.put(".team/roles/writer.md", "edited")
        fewer = {k: v for k, v in install.build().items()
                 if k not in (".team/roles/writer.md", ".team/roles/tester.md")}
        with mock.patch.object(install, "build", return_value=fewer):
            result = install.install(self.app)
        self.assertEqual(result["removed"], [".team/roles/tester.md"])
        self.assertTrue((self.app / ".team/roles/writer.md").exists())

    def test_new_app_gets_the_starter_but_keeps_what_is_there(self):
        self.put("AGENTS.md", "mine")
        added = install.start(self.app)
        install.install(self.app)
        self.assertEqual((self.app / "AGENTS.md").read_text(encoding="utf-8").split("\n")[0], "mine")
        for rel in (".gitignore", ".gitattributes", ".env.example", "README.md", "DESIGN.md", "CHANGELOG.md", "LICENSE", ".github/workflows/checks.yml"):
            self.assertIn(rel, added)
            self.assertTrue((self.app / rel).is_file())
        self.assertFalse(install.start(self.app))
        self.assertFalse(any(install.install(self.app).values()))

    def test_t3_buttons_run_scripts_that_exist_and_belong_to_the_app(self):
        files = install.build()
        for button in json.loads(files["t3.json"])["scripts"]:
            self.assertTrue(button["command"].startswith(".\\.team\\run.cmd "))
            self.assertIn(".team/" + button["command"].split()[1], files)
        self.put("t3.json", "{}")
        install.install(self.app)
        self.assertEqual((self.app / "t3.json").read_text(encoding="utf-8"), "{}")


class Cleanup(AppCase):
    def setUp(self):
        super().setUp()
        self.put(".gitignore", "*.log\nnode_modules/\n.next/\n__pycache__/\n")
        self.put("package.json", "{}")

    def clean(self, *groups):
        with mock.patch("builtins.print"):
            cleanup.remove(self.app, groups or list(cleanup.REMOVABLE))

    def test_remove_takes_only_ignored_untracked_junk(self):
        junk = [self.put("server.log", days_old=30), self.put(".next/page.js"), self.put("node_modules/part/index.js"),
                self.put("scripts/__pycache__/a.pyc")]
        kept = [self.put("new.log"), self.put("tracked.log", days_old=30), self.put("dist/not-ignored.js"), self.put("src/page.tsx", days_old=300),
                self.put("notes/.next/no-app-here.js"), self.put(".env.local", "KEY=1", days_old=300)]
        git(self.app, "add", "-f", "tracked.log")
        self.clean()
        for path in junk:
            self.assertFalse(path.exists(), path)
        for path in kept:
            self.assertTrue(path.exists(), path)

    def test_a_build_folder_with_one_tracked_file_stays_whole(self):
        self.put(".next/keep.js")
        other = self.put(".next/other.js")
        git(self.app, "add", "-f", ".next/keep.js")
        self.clean("build")
        self.assertTrue(other.exists())

    def test_another_project_inside_is_never_touched(self):
        """A work copy in a folder this project ignores still holds somebody's work."""
        self.put("a.txt")
        git(self.app, "add", ".")
        git(self.app, "commit", "-m", "x")
        git(self.app, "worktree", "add", ".next/copy", "-b", "other")
        inside = [self.app / ".next/copy/a.txt", self.put(".next/copy/old.log", days_old=30)]
        bare = self.app / ".next/backup.git"
        git(self.app, "init", "--bare", str(bare))
        inside.append(bare / "HEAD")
        beside = self.put("copies/site/old.log", days_old=30)
        git(self.app / "copies/site", "init")
        self.clean()
        for path in [*inside, beside]:
            self.assertTrue(path.exists(), path)

    def test_never_follows_a_link_out(self):
        outside = self.app.parent / "outside"
        outside.mkdir()
        (outside / "keep.txt").write_text("x")
        try:
            (self.app / "node_modules").symlink_to(outside, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                self.skipTest("links not allowed here")
            subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                            "New-Item -ItemType Junction -Path node_modules -Target ../outside"],
                           cwd=self.app, check=True, capture_output=True)
        self.clean("packages")
        self.assertTrue((outside / "keep.txt").exists())

    def test_finds_duplicates(self):
        self.put("a.bin", "z" * 60_000)
        self.put("b.bin", "z" * 60_000)
        git(self.app, "add", ".")
        self.assertEqual(cleanup.duplicates(self.app)[0][1], ["a.bin", "b.bin"])

    def test_report_changes_nothing(self):
        self.put("old.log", days_old=30)
        self.put("one.txt")
        git(self.app, "add", "one.txt")
        git(self.app, "commit", "-m", "x")
        before = sorted(self.app.rglob("*"))
        with mock.patch("builtins.print"):
            cleanup.report(self.app)
        self.assertEqual(before, sorted(self.app.rglob("*")))


class Precheck(AppCase):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(precheck_privacy, "words", return_value=["Sample Person"])  # never this PC's own list
        patch.start()
        self.addCleanup(patch.stop)
        self.put("README.md")
        self.save("start")
        git(self.app, "checkout", "-b", "job")

    def save(self, message):
        git(self.app, "add", "-A")
        git(self.app, "commit", "-m", message)

    def result(self, *allow):
        found, _ = precheck.check(self.app, "main", allow)
        return [k for k, _ in found], " ".join(t for _, t in found)

    def test_clean_branch_passes(self):
        self.put("src/a.py", "print(1)\n")
        self.save("work")
        self.assertEqual(self.result("src"), ([], ""))

    def test_unsaved_work_and_main_fail(self):
        self.put("src/a.py")
        self.assertIn("aren't saved", self.result()[1])
        git(self.app, "stash", "-u")
        git(self.app, "checkout", "main")
        self.assertIn("main version", self.result()[1])

    def test_outside_folders_fails_even_for_a_similar_name(self):
        self.put("src2/a.py")
        self.save("work")
        self.assertIn("outside", self.result("src")[1])

    def test_leftovers_conflicts_and_keys_fail(self):
        self.put("docs/TMP_test.md")
        self.put("src/a.py", "<<<<<<< HEAD\na\n=======\nb\n>>>>>>> other\n")
        self.put("src/b.py", "key = 'ghp_" + "a" * 36 + "'\n")
        self.save("work")
        kinds, text = self.result()
        self.assertEqual(kinds, ["FAIL"] * 3)
        for word in ("Leftover", "conflict", "key or password"):
            self.assertIn(word, text)

    def test_proof_films_stay_on_the_pc(self):
        self.put("docs/captures/walk.mp4", "x" * 3_000_000)
        self.put("docs/captures/run.mp4", "y" * 3_000_000)
        self.put("public/hero.png", "z" * 4_900_000)
        git(self.app, "add", ".")
        git(self.app, "commit", "-m", "films")
        found = [text for kind, text in precheck.check(self.app, "main")[0] if kind == "FAIL"]
        self.assertEqual(len(found), 1)
        self.assertIn("docs/captures/", found[0])

    def test_big_file_outside_lfs_fails(self):
        self.put("data/big.bin", "z" * 5_000_001)
        self.save("work")
        self.assertIn("Git LFS", self.result()[1])
        self.put(".gitattributes", "*.bin filter=lfs\n")
        git(self.app, "add", ".gitattributes")
        git(self.app, "commit", "-m", "lfs")
        # Adding a rule after committing a large blob does not migrate its bytes.
        self.assertIn("Git LFS", self.result()[1])

    def test_keys_and_env_files_fail(self):
        self.put(".env.local", "A=1")
        self.put(".env.example", "DATABASE_URL=postgres://app:change-me@localhost:5432/app\n")
        self.save("settings")
        found = [text for kind, text in precheck.check(self.app, "main")[0] if kind == "FAIL"]
        self.assertEqual(len(found), 1, found)
        self.assertIn(".env.local holds settings", found[0])
        for number, key in enumerate(("sk_" + "live_" + "a1" * 12, "GOCSPX-" + "a1" * 14, "whsec_" + "a1" * 16, "AKIA" + "A1" * 8,
                                      "postgres://app:" + "s3cretword" + "@ep-cool.neon.tech/db")):
            self.put("src/key.ts", f"const a{number} = '{key}'\n")
            self.save(f"key {number}")
            self.assertIn("src/key.ts looks like it holds a key", self.result()[1], key[:7])

    def test_risky_changes_wait_for_the_owner(self):
        for rel, words in (("db/migrations/002.sql", "the database"), ("src/auth/login.ts", "sign-in, access or payments"),
                           ("src/app/api/stripe/route.ts", "payments")):
            git(self.app, "checkout", "-B", "risky", "main")
            self.put(rel, "x\n")
            self.save("risky")
            kinds, text = self.result()
            self.assertEqual(kinds, ["LOOK"], rel)
            self.assertIn(words, text)
            self.assertIn("way back", text)
        git(self.app, "checkout", "-B", "calm", "main")
        self.put("src/author.ts", "x\n")
        self.put("docs/roles/guide.md", "x\n")
        self.save("calm")
        self.assertEqual(self.result(), ([], ""))

    def test_checks_never_run_on_the_owners_pc(self):
        self.put(".github/workflows/a.yml", "runs-on: self-hosted\n")
        self.save("workflow")
        self.assertIn("own PC", self.result()[1])

    def test_personal_info_is_part_of_the_check(self):
        self.put("src/a.ts", "// made for sample person\n")
        self.save("name")
        self.assertIn("src/a.ts:1 has a word from the private list", self.result()[1])

    def test_keys_are_found_whatever_the_file_is_called(self):
        self.put("deploy_key", "-----BEGIN OPENSSH " + "PRIVATE KEY-----\nabc\n")
        self.save("key")
        self.assertIn("deploy_key looks like it holds a key", self.result()[1])

    def test_github_checks_have_to_be_green(self):
        flows = {"app": "name: App\non:\n  pull_request:\n    branches: [main, 'release/*']\n  push:\n    branches: [main]\n",
                 "list": "name: List\non:\n  pull_request:\n    types: [opened]\n    branches:\n      - main\n",
                 "docs": "name: Docs\non:\n  pull_request:\n    paths: [docs]\n", "other": "name: Other\non:\n  pull_request:\n    branches: [old]\n",
                 "not": "name: Not\non:\n  pull_request:\n    branches-ignore: [main]\n", "nightly": "name: Nightly\non:\n  schedule:\n    - cron: '0 1 * * *'\n"}
        for name, text in flows.items():
            self.put(f".github/workflows/{name}.yml", text)
        self.save("workflows")
        head = cleanup.git(self.app, "rev-parse", "HEAD").strip()
        git(self.app, "update-ref", "refs/remotes/origin/main", head)
        self.assertEqual(precheck.expected(self.app, head, "main"), ["App", "List"])
        self.assertEqual(precheck.expected(self.app, head, "release/2"), ["App", "Not"])
        self.assertIsNone(precheck.expected(self.app, "0" * 40, "main"))
        git(self.app, "checkout", "main")  # what's in this folder now doesn't matter

        def ask(*runs, code=0, commit=head, now=head):
            rollup = [dict(zip(("name", "workflowName", "status", "conclusion"), r)) if len(r) == 4 else dict(zip(("context", "state"), r)) for r in runs]
            answer = mock.Mock(returncode=code, stdout=json.dumps({"headRefOid": now, "baseRefName": "main", "statusCheckRollup": rollup}))
            real = subprocess.run
            with mock.patch.object(precheck.subprocess, "run", side_effect=lambda command, **more: answer if command[0] == "gh" else real(command, **more)), \
                    mock.patch.object(precheck, "ours", return_value=None):
                return " ".join(f"{kind} {text}" for kind, text in precheck.green(self.app, 1, commit))

        good = ("app", "App", "COMPLETED", "SUCCESS"), ("list", "List", "COMPLETED", "SUCCESS")
        self.assertEqual(ask(*good, ("extra", "Docs", "COMPLETED", "SKIPPED"), ("Vercel", "SUCCESS")), "")
        self.assertIn("'privacy' didn't pass", ask(*good, ("privacy", "Team", "COMPLETED", "FAILURE")))
        self.assertIn("'Vercel' didn't pass", ask(*good, ("Vercel", "FAILURE")))
        self.assertIn("still running", ask(*good, ("privacy", "Team", "IN_PROGRESS", "")))
        self.assertIn("'App' never ran", ask(("other", "Other", "COMPLETED", "SUCCESS")))
        self.assertIn("no checks", ask())
        self.assertIn("just now", ask(*good, now="def"))
        self.assertIn("Couldn't read", ask(*good, code=1))
        git(self.app, "checkout", "-B", "fewer", head)
        (self.app / ".github/workflows/app.yml").unlink()
        self.save("fewer")
        fewer = cleanup.git(self.app, "rev-parse", "HEAD").strip()
        self.assertEqual(ask(good[1], commit=fewer, now=fewer), "LOOK This pull request takes out or changes when the check 'App' runs")

    def test_a_pull_request_is_checked_here_with_the_private_list(self):
        self.put("a.md", "Sample Person\n")
        self.save("a")
        head = cleanup.git(self.app, "rev-parse", "HEAD").strip()
        self.assertIn("private list", precheck.nothing_private(self.app, head)[0][1])
        git(self.app, "checkout", "main")
        self.assertIn("private list", precheck.nothing_private(self.app, head)[0][1])
        self.assertIn("own text", precheck.nothing_private(self.app, "main", "Hi Sample Person")[0][1])
        with mock.patch.object(precheck_privacy, "words", return_value=None):
            self.assertIn("FAIL", [kind for kind, text in precheck.nothing_private(self.app, head) if "word list" in text])
        self.assertEqual(precheck.nothing_private(self.app, "0" * 40)[0][0], "FAIL")

    def test_sign_off_line(self):
        head = "abc1234" + "0" * 33

        def kinds(line):
            return [k for k, _ in precheck.signed_off(line, head)]

        self.assertEqual(kinds("All good, trust me"), ["FAIL"])
        self.assertEqual(kinds(precheck.EXAMPLE), [])
        self.assertEqual(kinds("- **CHECK:** small".replace("**", "") + " | built by Lead | checked by Lead | PASS | abc1234"), [])
        self.assertEqual(kinds("CHECK: medium | built by Claude A | checked by claude a | PASS | abc1234"), ["FAIL"])
        self.assertEqual(kinds("CHECK: large | built by A | checked by tester B | PASS | abc1234"), ["FAIL"])
        self.assertEqual(kinds("CHECK: large | built by A | checked by tester B and reviewer C | PASS | `abc1234`"), [])
        self.assertEqual(kinds(precheck.EXAMPLE.replace("PASS", "SEND BACK")), ["FAIL"])
        self.assertEqual(kinds(precheck.EXAMPLE.replace("abc1234", "def5678")), ["FAIL"])
        self.assertEqual(kinds(precheck.EXAMPLE.replace("PASS", "SEND BACK") + "\n" + precheck.EXAMPLE), [])


class Setup(AppCase):
    def found(self):
        return {text: kind for kind, text in check_setup.team_files(self.app)}

    def test_team_files(self):
        self.assertEqual(list(self.found().values()), ["FIX"])
        install.install(self.app)
        self.assertEqual(list(self.found().values()), ["OK"])
        path = self.app / ".team/lead.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(list(self.found().values()), ["OK"])
        self.put(".team/rules.md", "edited")
        (self.app / ".team/lead.md").unlink()
        self.assertEqual(sorted(self.found().values()), ["FIX", "LOOK"])

    def test_practice_job_has_the_planted_problems(self):
        folder = self.app / "practice"
        check_setup.practice(folder)
        with mock.patch.object(precheck_privacy, "words", return_value=["Sample Person"]):
            found, changed = precheck.check(folder, "main", ["src"])
        self.assertEqual([k for k, _ in found], ["FAIL", "FAIL"])
        spot = {}
        exec((folder / "src/discount.py").read_text(encoding="utf-8"), spot)
        self.assertEqual((spot["discount"](0), spot["discount"](0, sale=True)), (50, 40))
        self.assertLess(spot["discount"](29, sale=True), 0)
        with self.assertRaises(SystemExit):
            check_setup.practice(folder)


class Usage(unittest.TestCase):
    NOW = 1_800_000_000

    def lines(self, used, days):
        return " ".join(usage.describe({10080: (used, self.NOW + days * 86400)}, self.NOW))

    def test_advice(self):
        self.assertIn("Reserve low", self.lines(100, 5))
        self.assertNotIn("push", self.lines(40, 1))
        self.assertIn("60% left", self.lines(40, 5))
        self.assertIn("has reset", self.lines(100, -1))

    def test_reads_newest_numbers_and_skips_broken_lines(self):
        def line(used):
            return json.dumps({"payload": {"type": "token_count", "rate_limits": {
                "primary": {"used_percent": 5, "window_minutes": 300, "resets_at": self.NOW},
                "secondary": {"used_percent": used, "window_minutes": 10080, "resets_at": self.NOW}}}})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sessions/2026/12/16/rollout.jsonl"
            path.parent.mkdir(parents=True)
            path.write_text("\n".join([line(10), line(62), '{"rate_limits" broken', '{"payload": {"rate_limits": null}}']))
            self.assertEqual(usage.latest(Path(temp))[1][10080], (62.0, self.NOW))
            self.assertEqual(usage.latest(Path(temp) / "none"), (None, {}))


class Local(unittest.TestCase):
    def test_picks_the_biggest_that_fits(self):
        models = [{"name": "small", "size": 4e9}, {"name": "good", "size": 8e9}, {"name": "huge", "size": 18e9},
                  {"name": "nomic-embed", "size": 9e9}]
        self.assertEqual(ask_local.pick(models, 10), "good")
        self.assertIsNone(ask_local.pick(models, 1))

    def test_stays_off_while_unreal_is_open_or_unknown(self):
        for state in (True, None):
            with mock.patch.object(ask_local, "busy", return_value=state), \
                    mock.patch.object(sys, "argv", ["x", "hi"]), mock.patch.object(ask_local, "call") as call, \
                    self.assertRaises(SystemExit):
                ask_local.main()
            call.assert_not_called()

    def test_asks_and_frees_the_card(self):
        seen = []

        class Fake(BaseHTTPRequestHandler):
            def reply(self, data):
                body = json.dumps(data).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                self.reply({"models": [{"name": "good", "size": 8e9}]})

            def do_POST(self):
                seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.reply({"message": {"content": "two errors"}})

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with tempfile.TemporaryDirectory() as temp:
            log = Path(temp) / "long.log"
            log.write_text("start" + "x" * 90_000 + "the end")
            with mock.patch.dict(os.environ, {"OLLAMA_HOST": f"127.0.0.1:{server.server_port}", "no_proxy": "127.0.0.1"}), \
                    mock.patch.object(ask_local, "busy", return_value=False), \
                    mock.patch.object(sys, "argv", ["x", "errors?", "--file", str(log)]), mock.patch("builtins.print") as out:
                ask_local.main()
        self.assertIn("two errors", out.call_args[0][0])
        sent = seen[0]
        self.assertEqual((sent["model"], sent["keep_alive"]), ("good", 0))
        text = sent["messages"][1]["content"]
        self.assertTrue("start" in text and text.endswith("the end") and len(text) < 37_000)


if __name__ == "__main__":
    unittest.main()
