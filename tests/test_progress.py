import json
from unittest import mock

from test_board import WithHub, board
from test_team import AppCase, git, install, precheck


class Progress(WithHub):
    def test_repair_issue_numbers_and_requeue_without_closing(self):
        old = board.take(board.template(), "Plan (#3, #4)", "Lead", "Started", "Try", "plan")
        fixed = old.replace("#3, #4", "#3")
        board.check_edits(self.app, old, fixed)
        board.check_edits(self.app, fixed, fixed.replace("#3", "#4"))
        waiting = board.template().replace("1. The next job.", "1. Plan (#3).\n2. The next job.")
        board.check_edits(self.app, fixed, waiting)
        self.assertIn(3, self.hub.issues)

    def test_manual_edits_cannot_skip_the_issue_or_question_rules(self):
        start = board.template()
        active = board.take(start, "Schedule (#3)", "Lead", "Started", "Try", "plan")
        board.check_edits(self.app, start, active)
        self.stopped(board.check_edits, self.app, active, start)
        for bad in (active.replace(" (#3)", ""), board.ask(start, "Tomorrow?"),
                    start.replace("The next job.", "Schedule."), active.replace("The next job.", "Another (#3).")):
            self.stopped(board.check_edits, self.app, start, bad)
        self.hub.write(5, active.replace(" (#3)", ""))
        self.assertEqual(precheck.on_board(self.app, "plan", gate=True)[0][0], "FAIL")

    def test_uncertain_save_identifies_the_issue_to_check(self):
        self.hub.write(5, board.take(board.template(), "Plan (#3)", "Lead", "Started", "Try", "plan"))
        with mock.patch.object(board, "page_before", return_value=None):
            self.assertIn("close #3", self.stopped(board.finish, self.app, "#3", "Lead", "#4"))
        self.assertIn(3, self.hub.issues)

    def test_existing_board_is_pinned_again(self):
        self.stopped(board.new, self.app)
        self.assertEqual(self.hub.pinned, 5)

    def test_only_active_chats_on_verified_private_repos(self):
        text = board.take(board.template(), "Plan (#3)", "Lead", "Active", "Try it", "plan")
        path = self.base / "userdata"
        path.mkdir()
        (path / "environment-id").write_text("pc")
        with mock.patch.dict("os.environ", {"T3CODE_HOME": str(self.base), "T3CODE_THREAD_ID": "one"}), \
                mock.patch.object(board, "origin", return_value=("example", "app")), \
                mock.patch.object(board, "ask_gh", return_value={"visibility": "PRIVATE"}) as repo:
            first = board.ready(self.app, text, "Lead")
            self.assertIn("Chats: [Lead](https://app.t3.codes/threads/pc/one)", first)
            second = board.take(first, "Photos (#4)", "B", "Active", "Try it", "photos")
            with mock.patch.dict("os.environ", {"T3CODE_THREAD_ID": "two"}):
                second = board.ready(self.app, second, "B")
            self.assertEqual(second.count("Chats:"), 1)
            self.assertIn("/one) · [B](https://app.t3.codes/threads/pc/two)", second)
            self.assertNotIn("[Lead]", board.ready(self.app, board.done(second, "#3", "Lead", "#5"), "Lead"))
            repo.return_value = {"visibility": "PUBLIC"}
            self.assertNotIn("threads/", board.ready(self.app, second, "B"))
            repo.side_effect = SystemExit("offline")
            self.assertNotIn("threads/", board.ready(self.app, second, "B"))

    def test_close_only_a_real_issue_after_saving(self):
        self.hub.write(5, board.take(board.template(), "Plan (#3)", "Lead", "Active", "Try", "plan"))
        with mock.patch.object(board, "gh", wraps=self.hub) as hub:
            self.stopped(board.finish, self.app, "#3", "Other", "#4")
            self.assertIn(3, self.hub.issues)
            board.finish(self.app, "#3", "Lead", "#4")
            hub.assert_called_with(self.app, "issue", "close", "3", "--reason", "completed")
        self.assertNotIn(3, self.hub.issues)
        self.assertFalse(board.table(self.hub.issues[5]["body"], "Doing now"))
        self.stopped(board.job_issue, self.app, "Unnumbered")
        for issue in ({"pull_request": {}}, {"title": "BOARD | app"}, {"title": "Old", "state": "closed"}):
            with mock.patch.object(board, "gh", return_value=json.dumps(issue)):
                self.stopped(board.job_issue, self.app, "Plan (#3)")

    def test_question_needs_reason_and_two_to_four_choices(self):
        for q in ("Keep it?", "Keep it? Answers: A / B", "Keep it? Why. Answers: A", "Keep it? Why. Answers: A / B / C / D / E"):
            self.stopped(board.question, q)
        self.assertTrue(board.question("Keep it? It saves time. Answers: Yes / No"))


class Files(AppCase):
    def test_starter_is_made_once(self):
        install.install(self.app, fresh=True)
        path = self.app / "docs/milestones.md"
        self.assertEqual(path.read_text().count("Not done"), 5)
        self.assertTrue((self.app / ".team/showcase.md").exists())
        path.write_text("Our milestones")
        install.install(self.app, fresh=True)
        self.assertEqual(path.read_text(), "Our milestones")

    def test_reminders_read_the_pr_not_loose_files(self):
        self.put("README.md")
        git(self.app, "add", ".")
        git(self.app, "commit", "-m", "Start")
        git(self.app, "switch", "-c", "new-look")
        self.put("src/view.tsx")
        git(self.app, "add", ".")
        git(self.app, "commit", "-m", "Look")
        self.put("CHANGELOG.md", "## Unreleased\n- View a week\n")
        self.put("docs/showcase/1.jpg")
        self.assertEqual(len(precheck.progress(self.app, "HEAD", "main")), 2)
        git(self.app, "add", ".")
        git(self.app, "commit", "-m", "Show the change")
        self.assertEqual(precheck.progress(self.app, "HEAD", "main"), [])
