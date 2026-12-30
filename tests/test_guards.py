"""The free checks that keep private words, and old looks out."""
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from test_team import AppCase, ROOT, git
import look
import privacy

LIST = ["Sample Person", "Harbor Bakery", "ab"]


class Privacy(AppCase):
    def setUp(self):
        super().setUp()
        self.put("README.md", "start\n")
        self.save("start")
        git(self.app, "checkout", "-b", "job")

    def save(self, message, email="1+me@users.noreply.github.com"):
        git(self.app, "add", "-A")
        git(self.app, "-c", f"user.email={email}", "commit", "--allow-empty", "-m", message)

    def found(self, base="main", private=LIST, text=""):
        return [line for kind, line in privacy.check(self.app, base, private, text) if kind == "FAIL"]

    def test_patterns(self):
        search = privacy.matcher(LIST)
        for line in ("mail pat.smith@" + "gmail.com", "C:\\Users\\" + "pat\\Projects", "/home/" + "pat/app", "c:/users/" + "pat/x", "http://192.168." + "1.20:8080",
                     "10.0." + "0.5", "call 415-" + "867-5309", "by SAMPLE_PERSON", "sample  person's app", "harbor-bakery.png"):
            self.assertTrue(privacy.wrong(line, search), line)
        for line in ("you@example.com", "\\n@AGENTS.md", "git@github.com:sample/kitchen.git", "1+me@users.noreply.github.com", "C:\\Users\\you\\app", "/home/node/app", "/Users/<name>/x",
                     "import x from '@scope/part@1.2.3'", "version 10.0.1", "127.0.0.1", "call 415-555-0134", "2026-12-21", "samplepersonal", "an ab test",
                     "https://user:pw@db.example.com", "npm i left@1.0.0"):
            self.assertEqual(privacy.wrong(line, search), "", line)

    def test_only_new_lines_count_until_it_goes_public(self):
        git(self.app, "checkout", "main")
        self.put("old.md", "one\nSample Person\n")
        self.save("old")
        git(self.app, "checkout", "-B", "job")
        self.put("new.md", "a\nb\nHarbor Bakery\n")
        self.save("new")
        self.assertEqual(self.found(), ["new.md:3 has a word from the private list"])
        self.assertEqual(len(self.found(base=None)), 2)

    def test_a_word_that_was_taken_out_again_still_counts(self):
        """Its history would go public with the repo."""
        self.put("a.md", "x\nHarbor Bakery\n")
        self.save("one")
        self.put("a.md", "x\n")
        self.save("two")
        for base in "main", None:
            self.assertEqual(len(self.found(base)), 1)
            self.assertIn("An older version of a.md, in commit", self.found(base)[0])
        git(self.app, "checkout", "main")
        self.assertEqual(self.found("main"), [])
        self.assertEqual(len(self.found(None)), 1)  # another branch would go along too

    def test_a_word_written_while_solving_a_conflict(self):
        self.put("a.md", "ours\n")
        self.save("ours")
        git(self.app, "checkout", "main")
        self.put("a.md", "theirs\n")
        self.put("big.md", "from main\n")
        self.save("theirs")
        git(self.app, "checkout", "job")
        with self.assertRaises(Exception):
            git(self.app, "merge", "main")
        self.put("a.md", "for Sample Person\n")
        self.put("harbor-bakery.txt", "")
        self.save("merge")
        (self.app / "harbor-bakery.txt").unlink()
        self.put("a.md", "both\n")
        self.save("clean")
        for base in "main", None:
            found = " ".join(self.found(base))
            self.assertIn("An older version of a.md", found)
            self.assertIn("The name of ***.txt", found)

    def test_it_stops_when_git_cannot_answer(self):
        with self.assertRaises(SystemExit):
            privacy.check(self.app, "no-such-branch", LIST)

    def test_names_of_empty_files_and_pictures_and_people(self):
        self.put("harbor-bakery.txt", "")
        (self.app / "sample_person.png").write_bytes(b"\0\1\2")
        self.save("files")
        for base in "main", None:
            self.assertEqual(sorted(self.found(base)), ["The name of ***.png has a word from the private list", "The name of ***.txt has a word from the private list"])
        git(self.app, "checkout", "-B", "job", "main")
        self.save("a", email="1+sample.person@users.noreply.github.com")
        self.assertIn("signed with a word from the private list", self.found()[0])
        git(self.app, "checkout", "-B", "job", "main")
        git(self.app, "-c", "user.name=Sample Person", "commit", "--allow-empty", "-m", "b")
        self.assertTrue(any("signed with a word" in line for line in self.found()))

    def test_it_never_says_the_word(self):
        self.put("Sample Person/a.md", "Sample Person " + "pat@" + "bakery.co\n")
        self.save("for Sample Person")
        out = " ".join(self.found(text="hi Sample Person"))
        for word in "sample", "person", "bakery.co":
            self.assertNotIn(word, out.lower().replace("personal", ""))
        self.assertIn("The name of ***/a.md", out)
        self.assertIn("The message of commit", out)
        self.assertIn("The pull request's own text", out)

    def test_commits_need_the_noreply_address(self):
        self.save("a", email="pat@" + "bakery.co")
        self.assertIn("real email address", self.found()[0])

    def test_a_removed_word_still_shows_before_going_public(self):
        """The file is clean now, but the message of an old commit isn't."""
        self.save("Sample Person's list")
        self.save("later")
        self.assertIn("The message of commit", self.found(base=None)[0])

    def test_marked_lines_are_fine_but_never_for_private_words(self):
        self.put("a.md", "192.168." + "1.1 privacy: ok\nSample Person privacy: ok\n")
        self.save("a")
        self.assertEqual(self.found(), ["a.md:2 has a word from the private list"])

    def test_licences_and_lock_files_may_hold_the_makers_address(self):
        self.put("LICENSE", "by someone@" + "maker.org\n")
        self.put("package-lock.json", "someone@" + "maker.org\n")
        self.save("a")
        self.assertEqual(self.found(), [])

    def test_the_list_comes_from_the_secret_or_this_pc(self):
        path = Path(self.app.parent, "words.txt")
        with mock.patch.object(privacy, "WORDS", path), mock.patch.dict("os.environ", {"PRIVATE_WORDS": ""}):
            self.assertIsNone(privacy.words())
            self.assertIn("LOOK", [kind for kind, _ in privacy.check(self.app, "main", privacy.words())])
            path.write_text("# note\n\n  Sample   Person \n", encoding="utf-8-sig")
            self.assertEqual(privacy.words(), ["Sample Person"])
            with mock.patch.dict("os.environ", {"PRIVATE_WORDS": "One\nTwo"}):
                self.assertEqual(privacy.words(), ["One", "Two"])

    def test_the_command_fails_out_loud(self):
        self.put("a.md", "Sample Person\n")
        self.save("a")
        out = io.StringIO()
        with mock.patch.object(privacy, "words", return_value=LIST), mock.patch.object(Path, "cwd", return_value=self.app), \
                mock.patch.object(sys, "argv", ["privacy.py"]), redirect_stdout(out), self.assertRaises(SystemExit) as stop:
            privacy.main()
        self.assertEqual(stop.exception.code, 1)
        self.assertTrue(out.getvalue().endswith("FAIL  personal info\n"))


class Look(AppCase):
    def setUp(self):
        super().setUp()
        self.home = self.app.parent / "theme"
        self.home.mkdir()
        for name, text in (("README.md", "# Look\nVersion 2026-12-16\n"), ("tokens.css", ":root { --a: #fff; }\n"), ("parts/button.css", "x")):
            path = self.home / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.put("package.json", "{}")
        self.save("start")

    def save(self, message):
        git(self.app, "add", "-A")
        git(self.app, "commit", "--allow-empty", "-m", message)

    def copy(self):
        with mock.patch("builtins.print"):
            look.update(self.app, self.home)
        self.save("look")
        git(self.app, "checkout", "-B", "job")

    def found(self, newest="2026-12-16"):
        return [f"{kind} {text}" for kind, text in look.check(self.app, "main", newest)]

    def test_versions(self):
        self.assertIn("LOOK This app doesn't have the family look", self.found()[0])
        self.copy()
        self.assertEqual(self.found(), [])
        self.assertIn("FAIL This app has look 2026-12-16, and 2027-01-02 is out", self.found("2027-01-02")[0])
        self.assertIn("LOOK This app has look 2026-12-16, newer", self.found("2026-11-30")[0])
        self.assertIn("LOOK Couldn't read", self.found("")[0])
        self.assertLess(look.order("1.9.0"), look.order("1.10.0"))

    def test_old_look_warns_only_for_team_and_progress_files(self):
        self.copy()
        for name in (".team/board.py", ".github/workflows/team-checks.yml", "AGENTS.md",
                     "README.md", "CHANGELOG.md", "docs/showcase/1.jpg", "docs/milestones.md"):
            self.put(name, "sample")
        self.save("install and document")
        self.assertIn("LOOK This app has look", self.found("2027-01-02")[0])
        self.assertFalse(look.progress_only(self.app, None))
        self.put("app.py", "pass")
        self.save("product change")
        self.assertIn("FAIL This app has look", self.found("2027-01-02")[0])

    def test_progress_does_not_excuse_changed_theme_or_moved_code(self):
        self.copy()
        self.put("README.md", "new")
        self.save("progress")
        self.put("theme/tokens.css", "changed")
        self.assertTrue(any("FAIL The look was changed" in x for x in self.found("2027-01-02")))
        git(self.app, "mv", "package.json", "CHANGELOG.md")
        git(self.app, "commit", "-m", "move")
        self.assertFalse(look.progress_only(self.app, "main"))

    def test_a_change_inside_the_app_fails(self):
        self.copy()
        path = self.app / "theme/tokens.css"
        lines = path.read_bytes().replace(b"\r\n", b"\n")
        for data in lines, lines.replace(b"\n", b"\r\n"):  # another PC's line endings aren't a change
            path.write_bytes(data)
            self.assertEqual(self.found(), [])
        self.put("theme/tokens.css", ":root { --a: #000; }\n")
        self.assertIn("changed inside this app, like theme/tokens.css", self.found()[0])

    def test_finds_the_team_folder_by_itself(self):
        with self.assertRaises(SystemExit):
            look.nearby(self.app)
        spot = self.app.parent / "app-team/theme"
        spot.mkdir(parents=True)
        (spot / "tokens.css").write_text("x", encoding="utf-8")
        self.assertEqual(look.nearby(self.app), spot)

    def test_the_look_kept_here_is_whole(self):
        root = Path(__file__).resolve().parent.parent
        self.assertTrue(look.here(root / "theme"))
        with mock.patch("builtins.print"):
            look.update(self.app, root / "theme")
        self.assertTrue((self.app / "theme/fonts/OFL.txt").is_file())
        self.assertTrue((self.app / "theme/themes.json").is_file())

    def test_a_look_that_was_never_copied_with_the_script(self):
        self.put("theme/README.md", "Version 2026-12-16\n")
        self.put("theme/tokens.css", "a\n")
        self.save("old way")
        git(self.app, "checkout", "-B", "job")
        self.assertIn("LOOK The look here wasn't copied", self.found()[0])
        self.put("theme/tokens.css", "b\n")
        self.save("by hand")
        self.assertIn("FAIL This branch changes theme/ by hand", self.found()[0])

    def test_a_private_word_in_a_file_name_is_covered(self):
        self.copy()
        self.put("src/sample-person.css", "a { color: #222222; }\n")
        self.save("a")
        for more in [], ["--all"]:
            out = io.StringIO()
            with mock.patch.object(privacy, "words", return_value=LIST), mock.patch.object(Path, "cwd", return_value=self.app), \
                    mock.patch.object(look, "home", return_value="2026-12-16"), mock.patch.object(sys, "argv", ["look.py", *more]), redirect_stdout(out):
                try:
                    look.main()
                except SystemExit:
                    pass
            self.assertIn("src/***.css", out.getvalue())

    def test_update_removes_only_what_it_brought(self):
        self.copy()
        self.put("theme/mine.css", "mine")
        self.save("mine")
        (self.home / "parts/button.css").unlink()
        (self.home / "README.md").write_text("Version 2027-01-02\n", encoding="utf-8")
        self.copy()
        self.assertFalse((self.app / "theme/parts/button.css").exists())
        self.assertTrue((self.app / "theme/mine.css").exists())
        self.put("theme/tokens.css", "unsaved")
        with self.assertRaises(SystemExit):
            self.copy()

    def test_written_by_hand(self):
        for line in ("color: #ff0000;", "background: rgb(1 2 3);", '<p style={{ color: "#fff" }}>', 'className="bg-[#123456]"', "font-family: Inter, sans-serif;",
                     'import { Inter } from "next/font/google"', "color: red;", "border: 1px solid black;", 'style={{ color: "white" }}', 'className="bg-red-500"', "font: 17px Georgia;", "font-size: 13px;", 'className="text-[13px]"', "fontSize: 13,"):
            self.assertTrue(look.by_hand(line), line)
        for line in ("color: var(--text);", "font-family: var(--font);", "font-size: var(--text-2);", 'href="#add"', 'href={"#add"}', '<Link to="#fee">', "// fixes #123", "#nav { display: none }",
                     'className="text-sm bg-panel"', "font: inherit;", "font: var(--font-body);", "color: var(--red);", "background: var(--white-2);", "// the color: a red one", 'className="text-muted border-line"', "color: #ff0000; /* look: ok, the user's own label color */"):
            self.assertEqual(look.by_hand(line), "", line)

    def test_only_new_lines_in_the_app_count(self):
        self.put("src/old.css", "a { color: #111111; }\n")
        self.copy()
        self.put("src/new.css", "a { color: #222222; }\n")
        self.put("tests/a.test.ts", 'const a = "#333333"\n')
        self.save("new")
        self.assertEqual(len(self.found()), 1)
        self.assertIn("src/new.css:1 writes its own color", self.found()[0])
        self.assertEqual(len(look.lines(self.app, None)), 2)


if __name__ == "__main__":
    unittest.main()
