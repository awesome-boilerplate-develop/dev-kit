"""Tests for home.py and for what the other scripts take from a home: standards, report ids and the board.
Usage: python3 scripts/test_home.py"""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import home
import ticket

SCRIPTS = pathlib.Path(__file__).resolve().parent
YML = """version: 1
standards: standards/   # shared
ticket:
  provider: azure
  org: o
  project: p
repos:
  shell:
    path: ./shell
    owns: "login, menu # not a comment"
  charts:
    path: ./my charts
    owns: don't guess
    run_with: [shell]
    run: docs/run.md
    before_pr: ["npm run scan -- --a=1,2", 'echo #1']
"""
CONFIG = "kit_version: \"1.25.0\"\nbase_branch: dev   # b\nhome: \"{home}\"\ncommands:\n  check: \"\"\n  test: \"npm test\"\n" \
         "baseline: green\nstandards:\n  kit: []\n  team: \"{team}\"\n  disable: []\n"


def rule(id):
    return f"---\nid: {id}\ntopic: {id.split('/')[0]}\nscope: project\nstatus: experimental\napplies_to: [\"**/*\"]\n---\n\n## Implement\n- C1 Do it.\n"


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], cwd=cwd, check=True, capture_output=True)


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(d.cleanup)
        self.tmp = pathlib.Path(d.name).resolve()
        self.home = self.tmp / "the home"
        self.charts = self.home / "my charts"
        for repo in (self.home, self.home / "shell", self.charts, self.tmp / "alone"):
            repo.mkdir(parents=True)
            git(repo, "init", "-q", "-b", "main")
            git(repo, "commit", "-q", "--allow-empty", "-m", "init")
        self.write(self.home / "home.yml", YML)
        self.write(self.home / "docs/run.md", "x\n")
        self.write(self.home / "standards/coding/shared.md", rule("coding/shared"))
        self.link(self.charts)

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def link(self, repo, to=None, team=""):
        self.write(repo / ".dev-kit/config.yml", CONFIG.format(home=(to or self.home).as_posix() if to != "" else "", team=team))

    def run_script(self, cwd, *args, script="home.py", code=0, env=None):
        r = subprocess.run([sys.executable, str(SCRIPTS / script), *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ, **(env or {})})
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout


class Find(Base):
    def test_from_the_home_and_its_folders(self):
        self.assertEqual(home.find(self.home), (self.home, None))
        self.assertEqual(home.find(self.home / "docs"), (self.home, None))

    def test_from_a_repo_and_its_folders(self):
        (self.charts / "src/a").mkdir(parents=True)
        self.assertEqual(home.find(self.charts / "src/a"), (self.home, None))

    def test_a_repo_inside_the_home_without_a_link_stays_on_its_own(self):
        self.assertEqual(home.find(self.home / "shell"), (None, None))

    def test_from_a_worktree_without_dev_kit_folder(self):
        git(self.charts, "worktree", "add", "-q", str(self.tmp / "wt"), "-b", "f")
        self.assertEqual(home.find(self.tmp / "wt"), (self.home, None))
        out = self.run_script(self.tmp / "wt", "repo")
        self.assertIn("repo: charts", out)
        self.assertIn(f"this worktree: {self.tmp / 'wt'}", out)
        self.assertIn(f"path: {self.charts}\n", out)

    def test_relative_and_tilde_links(self):
        self.write(self.charts / ".dev-kit/config.yml", "home: ..\n")
        self.assertEqual(home.find(self.charts)[0], self.home)
        self.write(self.charts / ".dev-kit/config.yml", 'home: "~/the home"\n')
        with mock.patch.dict(os.environ, {"HOME": str(self.tmp), "USERPROFILE": str(self.tmp)}):
            self.assertEqual(home.find(self.charts)[0], self.home)

    def test_no_home(self):
        for cmd in ("show", "repo", "check"):
            self.assertEqual(self.run_script(self.tmp / "alone", cmd), "no home\n")

    def test_link_to_nothing(self):
        self.link(self.charts, self.tmp / "gone")
        out = self.run_script(self.charts, "show")
        self.assertIn("no home\nnote: home:", out)

    def test_a_home_yml_of_another_tool(self):
        self.write(self.tmp / "alone/home.yml", "- hosts: all\n  tasks: []\n")
        self.assertEqual(self.run_script(self.tmp / "alone", "check"), "no home\n")

    def test_without_git(self):
        self.write(self.tmp / "plain/home.yml", YML)
        self.assertEqual(home.find(self.tmp / "plain")[0], self.tmp / "plain")


class Read(Base):
    def test_values(self):
        data = home.load(self.home)
        self.assertEqual((data["version"], data["standards"], data["notes"]), ("1", "standards/", []))
        self.assertEqual(data["repos"]["shell"]["owns"], "login, menu # not a comment")
        self.assertEqual(data["repos"]["charts"], {"path": "./my charts", "owns": "don't guess", "run_with": ["shell"], "run": "docs/run.md",
                                                   "before_pr": ["npm run scan -- --a=1,2", "echo #1"]})

    def test_block_list_and_single_value(self):
        self.write(self.home / "home.yml", "version: 1\nrepos:\n  a:\n    path: a\n    run_with:\n      - b\n      - \"c d\"   # x\n"
                                           "    before_pr: make scan\n  b:\n    path: 'it''s'\n")
        repos = home.load(self.home)["repos"]
        self.assertEqual(repos["a"], {"path": "a", "run_with": ["b", "c d"], "before_pr": ["make scan"]})
        self.assertEqual(repos["b"], {"path": "it's"})

    def test_errors_name_the_line(self):
        for no, text in ((3, "version: 1\nrepos:\n  a: ./a\n"), (4, "version: 1\nrepos:\n  a:\n    path\n"),
                         (4, "version: 1\nrepos:\n  a:\n    path: \"x\n"), (4, "version: 1\nrepos:\n  a:\n\tpath: x\n"),
                         (5, "version: 1\nrepos:\n  a:\n    path: x\n      owns: y\n"), (4, "version: 1\nrepos:\n  a:\n    run_with: [b\n"),
                         (5, "version: 1\nrepos:\n  a:\n    path: x\n  a:\n"), (4, "version: 1\nrepos:\n  a:\n    path: {x: y}\n"),
                         (5, "version: 1\nrepos:\n  a:\n    path: x\n    - y\n"), (2, "version: 1\nrepos: [a]\n")):
            with self.subTest(text=text):
                self.write(self.home / "home.yml", text)
                self.assertIn(f"home.yml line {no}:", self.run_script(self.home, "check", code=1))

    def test_unknown_key_is_a_note(self):
        self.write(self.home / "home.yml", YML + "    colour: red\nextra: 1\n")
        out = self.run_script(self.home, "check")
        self.assertIn("unknown key colour", out)
        self.assertIn("unknown key extra", out)

    def test_the_template_reads(self):
        text = (SCRIPTS.parent / "templates/home.yml").read_text(encoding="utf-8")
        self.write(self.home / "home.yml", text)
        self.assertEqual(home.load(self.home)["repos"], {})
        self.write(self.home / "home.yml", text.replace("\n  # ", "\n  ").replace("\n# ticket", "\nticket").replace("\n#   ", "\n  "))
        data = home.load(self.home)
        self.assertEqual((list(data["repos"]), data["notes"]), (["web", "charts"], []))
        self.assertEqual(data["repos"]["charts"]["before_pr"], ["npm run scan"])


class Commands(Base):
    def test_show(self):
        out = self.run_script(self.home, "show")
        self.assertIn(f"branch main  dev-kit 1.25.0, older than {home.kit_version()}: lacks ", out)
        self.assertIn("  base dev  baseline green  home ok", out)
        self.assertRegex(out, r"shell .*not set up")
        self.assertIn("board: azure o / p\n", out)

    def test_a_repo_set_up_by_an_older_dev_kit(self):
        self.assertIn("note: charts: set up by dev-kit 1.25.0, older than", self.run_script(self.home, "check"))
        cfg = self.charts / ".dev-kit/config.yml"
        text = cfg.read_text(encoding="utf-8")
        for now in (home.kit_version(), "99.0.0"):
            self.write(cfg, text.replace("1.25.0", now))
            self.assertNotIn("older than", self.run_script(self.home, "show") + self.run_script(self.home, "check"))
        self.write(cfg, text.replace("1.25.0", ""))
        self.assertIn("dev-kit (no version), older than", self.run_script(self.home, "show"))

    def test_an_old_version_alone_is_no_reason_to_update(self):
        full = (SCRIPTS.parent / "templates/config.yml").read_text(encoding="utf-8").replace('kit_version: ""', 'kit_version: "1.25.0"')
        self.assertEqual(home.lacking(full), "")
        self.assertEqual(home.lacking(full.replace("worktree:", "# worktree:").replace('  team: ""', "")), "lacks worktree, standards.team")
        self.assertEqual(home.lacking("kit_version: 1.25.0\n" + full[full.index("base_branch"):full.index("graph:")]), "lacks graph, standards")
        self.assertEqual(home.lacking(full.replace("  graphify: false", "  graphify: false\n  crg: true")), "still has graph.crg")
        self.write(self.charts / ".dev-kit/config.yml", full.replace('home: ""', f"home: {self.home.as_posix()}"))
        self.assertNotIn("older than", self.run_script(self.home, "show") + self.run_script(self.home, "check"))
        self.assertNotIn("Run /dk:init", self.run_script(self.charts, script="list_standards.py"))

    def test_a_repo_that_home_yml_does_not_have(self):
        self.assertNotIn("new:", self.run_script(self.home, "show"))
        git(self.home, "init", "-q", "-b", "main", "api")
        git(self.home / "api", "commit", "-q", "--allow-empty", "-m", "init")
        git(self.home / "shell", "worktree", "add", "-q", str(self.home / "shell-wt"))
        out = self.run_script(self.home, "show")
        self.assertIn("new: api  not in home.yml", out)
        self.assertEqual(out.count("new:"), 1)  # a worktree is no new repo
        self.assertIn("note: api: a git repo here that is not in home.yml", self.run_script(self.home, "check"))

    def test_board_of_the_home_and_of_a_repo(self):
        def board(folder):
            cwd = os.getcwd()
            os.chdir(folder)
            try:
                return ticket.board_config()
            finally:
                os.chdir(cwd)
        self.assertEqual(board(self.charts)["project"], "p")  # from home.yml
        self.write(self.home / ".dev-kit/config.yml", "ticket:\n  provider: jira\n  site: s.atlassian.net\n  project: H\n")
        self.assertEqual(board(self.charts)["site"], "s.atlassian.net")  # the home's config.yml wins over home.yml
        self.assertIn("board: jira s.atlassian.net / H\n", self.run_script(self.home, "show"))
        cfg = self.charts / ".dev-kit/config.yml"
        text = cfg.read_text(encoding="utf-8")
        self.write(cfg, text + "ticket:\n  profile: work\n")
        self.assertEqual((board(self.charts)["project"], board(self.charts)["profile"]), ("H", "work"))
        self.write(cfg, text + "ticket:\n  provider: azure\n  org: own\n  project: q\n")
        self.assertEqual(board(self.charts), {"provider": "azure", "org": "own", "project": "q"})
        self.assertIn("own board: azure own / q", self.run_script(self.home, "show"))
        self.assertIn("board: azure own / q", self.run_script(self.home, "scan"))
        self.assertEqual(board(self.tmp / "alone"), {})

    def test_repo_reads_the_config_live(self):
        out = self.run_script(self.home, "repo", "charts")
        for line in ("test: npm test", "base_branch: dev", f"run_with: shell  {self.home / 'shell'}", f"run: {self.home / 'docs/run.md'}",
                     "before_pr: npm run scan -- --a=1,2", "before_pr: echo #1"):
            self.assertIn(line + "\n", out)
        self.assertNotIn("check:", out)
        cfg = self.charts / ".dev-kit/config.yml"
        cfg.write_text(cfg.read_text(encoding="utf-8").replace("npm test", "make t"), encoding="utf-8")
        self.assertIn("test: make t\n", self.run_script(self.home, "repo", "charts"))

    def checkout(self):
        out = self.run_script(self.home, "repo", "charts")
        return next(x for x in out.splitlines() if x.startswith("checkout: "))

    def test_checkout_free_or_busy(self):
        git(self.tmp, "clone", "-q", "--bare", str(self.charts), str(self.tmp / "origin.git"))
        git(self.charts, "branch", "-m", "dev")
        git(self.charts, "remote", "add", "origin", str(self.tmp / "origin.git"))
        git(self.charts, "push", "-q", "origin", "dev")
        self.assertEqual(self.checkout(), "checkout: free (on dev)")
        git(self.charts, "switch", "-q", "-c", "feat")
        self.assertEqual(self.checkout(), "checkout: free (on feat)")
        self.write(self.charts / "a.txt", "x\n")
        self.assertIn("free", self.checkout())  # an untracked file does not follow a new branch into a commit by itself
        git(self.charts, "add", "a.txt")
        self.assertIn("busy: 1 uncommitted", self.checkout())
        git(self.charts, "commit", "-q", "-m", "a")
        self.assertIn("busy: on feat, not merged into origin/dev", self.checkout())
        git(self.charts, "push", "-q", "origin", "feat:dev")
        self.assertIn("free", self.checkout())
        self.write(self.charts / "a.txt", "y\n")
        git(self.charts, "switch", "-q", "--detach")
        git(self.charts, "commit", "-q", "-am", "b")
        self.assertIn("busy: 1 commit(s)", self.checkout())

    def test_worktrees_rule_and_own_skills(self):
        git(self.charts, "worktree", "add", "-q", str(self.tmp / "wt"), "-b", "feat/x")
        (self.charts / ".claude/skills/verify").mkdir(parents=True)
        cfg = self.charts / ".dev-kit/config.yml"
        cfg.write_text(cfg.read_text(encoding="utf-8") + "worktree: always   # x\n", encoding="utf-8")
        out = self.run_script(self.home, "repo", "charts")
        self.assertRegex(out, r"(?m)^worktree: .*wt  on feat/x$")
        self.assertIn("worktree rule: always\n", out)
        self.assertIn("its own skills: ", out)
        self.assertEqual(len([x for x in out.splitlines() if x.startswith("worktree: ")]), 1)

    def test_repo_unknown_or_missing(self):
        self.assertIn("its repos: shell, charts", self.run_script(self.home, "repo", "x", code=1))
        self.assertIn("no repo of", self.run_script(self.home, "repo", code=1))
        self.write(self.home / "home.yml", "version: 1\nrepos:\n  far:\n    path: ../far\n    clone: git@h:far.git\n")
        out = self.run_script(self.home, "repo", "far")
        self.assertIn("state: not on this machine\nclone: git@h:far.git", out)
        self.assertFalse((self.tmp / "far").exists())

    def test_check(self):
        self.assertIn("OK:", self.run_script(self.home, "check"))
        self.link(self.charts, self.tmp)
        self.write(self.home / "home.yml", YML.replace("[shell]", "[shell, nope]").replace("docs/run.md", "docs/no.md")
                   .replace("standards/ ", "gone/ ") + "  twin:\n    path: shell\n  bare:\n    owns: x\n")
        out = self.run_script(self.home, "check", code=1)
        for text in ("points to", "nope, which is no repo", "docs/no.md is no file", "gone/ is no folder", "twin: same path as shell", "bare: no path"):
            self.assertIn(text, out)

    def test_usage_and_nothing_written(self):
        before = sorted(self.home.rglob("*"))
        self.run_script(self.home, "nope", code=2)
        self.run_script(self.home, "check")
        self.assertEqual(before, sorted(self.home.rglob("*")))


class OtherScripts(Base):
    def listed(self, cwd):
        return self.run_script(cwd, script="list_standards.py")

    def test_standards_of_the_home(self):
        shared = f"{(self.home / 'standards/coding/shared.md').as_posix()}\tcoding/shared\tcoding\tteam"
        self.assertIn(shared, self.listed(self.charts))
        self.assertIn(shared, self.listed(self.home))
        self.assertNotIn("coding/shared", self.listed(self.home / "shell"))

    def test_own_rule_hides_the_shared_one(self):
        self.write(self.charts / ".dev-kit/standards/coding/shared.md", rule("coding/shared"))
        out = self.listed(self.charts)
        self.assertIn("coding/shared\tcoding\tproject", out)
        self.assertNotIn("\tteam", out)
        self.assertIn("note: coding/shared of the home is not used", out)

    def test_own_team_folder_goes_first(self):
        self.write(self.charts / "std/coding/team.md", rule("coding/team"))
        self.link(self.charts, team="std")
        out = self.listed(self.charts)
        self.assertIn("coding/team", out)
        self.assertNotIn("coding/shared", out)

    def test_broken_home_is_a_note(self):
        self.write(self.home / "home.yml", "version: 1\nrepos:\n  a: x\n")
        self.assertIn("note: ", self.listed(self.charts))
        self.link(self.charts, self.tmp / "gone")
        self.assertIn("going on without a home", self.listed(self.charts))

    def test_report_may_cite_a_shared_rule(self):
        rows = "\n".join(f"| minor | x | src/a.ts:1 | 90 | {rule} | open |" for rule in ("coding/shared#C1", "coding/shared#C9", "coding/nope#C1"))
        self.write(self.tmp / "r.md", f"# R\n\n### Certain findings\n| Severity | F | Where | Conf | Rule | Status |\n|---|---|---|---|---|---|\n{rows}\n")
        lines = [x for x in self.run_script(self.charts, str(self.tmp / "r.md"), script="check_report.py", code=1).splitlines() if "rule" in x]
        self.assertTrue(any("coding/nope" in x for x in lines), lines)
        self.assertTrue(any("C9" in x for x in lines), lines)
        self.assertFalse(any("C1" in x and "coding/shared" in x for x in lines), lines)

    def test_report_needs_the_commands_before_a_pr(self):
        def problems(rows, cwd):
            self.write(self.tmp / "r.md", f"# R\n\n## Commands run\n| Command | Result |\n|---|---|\n{rows}\n")
            return self.run_script(cwd, str(self.tmp / "r.md"), script="check_report.py", code=1)
        out = problems("| npm test | PASS |", self.charts)
        self.assertIn("requires `npm run scan -- --a=1,2`", out)
        self.assertIn("requires `echo #1`", out)
        self.assertNotIn("before a PR", problems("| `npm run scan -- --a=1,2` | PASS |\n| echo #1 | NOT RUN: no login |", self.charts))
        self.assertNotIn("before a PR", problems("| npm test | PASS |", self.home / "shell"))
        git(self.charts, "worktree", "add", "-q", str(self.tmp / "wt"), "-b", "f")
        self.assertIn("requires `echo #1`", problems("| npm test | PASS |", self.tmp / "wt"))
        self.write(self.home / "home.yml", "version: 1\nrepos:\n  a: x\n")
        self.assertIn("home.yml line 3", problems("| npm test | PASS |", self.charts))

    def test_board_of_the_home(self):
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.home)
        self.assertEqual(ticket.board_config(), {"provider": "azure", "org": "o", "project": "p"})
        self.write(self.home / ".dev-kit/config.yml", "ticket:\n  provider: jira\n  site: s\n")
        self.assertEqual(ticket.board_config(), {"provider": "jira", "site": "s"})
        os.chdir(self.charts)  # a repo without a board of its own uses the home's
        self.assertEqual(ticket.board_config(), {"provider": "jira", "site": "s"})


class Scan(Base):
    def test_a_folder_before_it_has_a_home(self):
        (self.home / "home.yml").unlink()
        self.write(self.home / ".gitignore", "/shell/\n")
        (self.home / "notes").mkdir()
        git(self.home / "shell", "remote", "add", "origin", "https://me:secret@example.com/o/shell.git")
        git(self.charts, "remote", "add", "origin", "git@example.com:o/charts.git")
        git(self.charts, "worktree", "add", "-q", str(self.home / "wt"), "-b", "f")
        out = self.run_script(self.home, "scan")
        self.assertIn("git: this folder is a repo\nhome.yml: none\n", out)
        self.assertIn("repo: shell  not in home.yml  not set up  home not linked  git ignores it  clone: https://example.com/o/shell.git\n", out)
        self.assertIn("repo: my charts  not in home.yml  dev-kit 1.25.0", out)
        self.assertIn("not ignored: /my charts/  clone: git@example.com:o/charts.git\n", out)
        self.assertIn(f"skipped: wt  worktree of {self.charts}\n", out)
        self.assertNotIn("notes", out)
        self.assertNotIn("secret", out)

    def test_a_token_alone_in_the_address(self):
        git(self.home / "shell", "remote", "add", "origin", "https://tok123@example.com/o/shell.git")
        self.assertIn("clone: https://example.com/o/shell.git", self.run_script(self.home, "scan"))

    def test_with_a_home(self):
        out = self.run_script(self.home, "scan")
        self.assertIn("home.yml: 2 repo(s)", out)
        self.assertIn("repo: my charts  in home.yml as charts  dev-kit 1.25.0  home ok", out)
        self.write(self.home / "home.yml", "version: 1\nrepos:\n  a: x\n")
        self.assertIn("home.yml line 3", self.run_script(self.home, "scan", code=1))

    def test_repos_of_home_yml_not_on_this_machine(self):
        self.write(self.home / "home.yml", "version: 1\nrepos:\n  a:\n    path: ./a b\n    clone: git@example.com:o/a.git\n  b:\n    path: ../b\n  shell:\n    path: ./shell\n")
        out = self.run_script(self.home, "scan")
        self.assertIn(f"missing: a  {self.home / 'a b'}  clone: git@example.com:o/a.git\nmissing: b  {self.tmp / 'b'}  no clone: in home.yml\n", out)
        self.assertNotIn("missing: shell", out)

    def test_no_repos_and_another_tool(self):
        self.write(self.tmp / "plain/home.yml", "- hosts: all\n")
        self.assertEqual(self.run_script(self.tmp / "plain", "scan"),
                         f"folder: {self.tmp / 'plain'}\ngit: none\nhome.yml: belongs to another tool\nno git repos below\nnew repos go in: ./repos/\n")

    def test_repos_in_a_folder(self):
        top = self.tmp / "h"
        for name in ("repos/web", "repos/api", "repos/web/vendor/lib", ".cache/x", "deep/er/y"):
            (top / name).mkdir(parents=True)
            git(top / name, "init", "-q", "-b", "main")
            git(top / name, "commit", "-q", "--allow-empty", "-m", "init")
        git(top, "init", "-q", "-b", "main")
        out = self.run_script(top, "scan")
        self.assertRegex(out, r"(?m)^repo: repos/web  not in home.yml .*not ignored: /repos/$")
        self.assertEqual(out.count("repo: "), 2)  # not inside a repo, not in a hidden folder, not two folders down
        self.assertIn("new repos go in: ./repos/\n", out)
        self.write(top / "home.yml", "version: 1\nrepos:\n  web:\n    path: ./repos/web\n")
        self.assertIn("new: repos/api  not in home.yml", self.run_script(top, "show"))
        self.assertIn("note: repos/api: a git repo here that is not in home.yml", self.run_script(top, "check"))
        self.write(top / "repos/notes.txt", "x")
        self.assertIn("not ignored: /repos/web/\n", self.run_script(top, "scan"))
        self.write(top / ".gitignore", "/repos/\n")
        self.assertIn("git ignores it", self.run_script(top, "scan"))

    def test_where_a_new_repo_goes(self):
        self.assertIn("new repos go in: ./\n", self.run_script(self.home, "scan"))
        self.write(self.tmp / "cloned/home.yml", "version: 1\nrepos:\n  a:\n    path: ./apps/a\n  b:\n    path: ../b\n")
        self.assertIn("new repos go in: ./apps/\n", self.run_script(self.tmp / "cloned", "scan"))


if __name__ == "__main__":
    unittest.main()
