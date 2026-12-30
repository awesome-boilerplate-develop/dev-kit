"""Tests for list_standards.py: sources, config forms, applies_to filtering, disable and missing ids.
Usage: python3 scripts/test_list_standards.py"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent / "list_standards.py"
KIT = SCRIPT.parent.parent


def standard(id, applies='"**/*"'):
    topic = id.split("/")[0]
    return f"---\nid: {id}\ntopic: {topic}\nscope: project\nstatus: experimental\napplies_to: [{applies}]\n---\n\n## Implement\n- U1 Do it.\n"


class ListStandards(unittest.TestCase):
    def repo(self, files):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        root = pathlib.Path(d.name)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
        for rel, text in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        return root

    def run_list(self, root, *args):
        r = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=root, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def ids(self, out):
        return [line.split("\t")[1] for line in out.splitlines() if "\t" in line]

    def test_project_files_in_subfolders_without_config(self):
        root = self.repo({".dev-kit/standards/ui/table.md": standard("ui/table"),
                          ".dev-kit/standards/api/mock.md": standard("api/mock")})
        out = self.run_list(root)
        self.assertEqual(self.ids(out), ["api/mock", "ui/table"])
        self.assertIn("no .dev-kit/config.yml", out)

    def test_ignored_folder_still_listed(self):
        root = self.repo({".dev-kit/.gitignore": "*\n", ".dev-kit/standards/ui/table.md": standard("ui/table")})
        self.assertEqual(self.ids(self.run_list(root)), ["ui/table"])

    def worktree(self, files, copy=None):
        root = self.repo(files)
        def git(*a):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=root, check=True, capture_output=True)
        git("add", "-A")
        git("commit", "-q", "--allow-empty", "-m", "x")
        git("worktree", "add", "-q", ".worktrees/w", "-b", "w")
        for rel, text in (copy or {}).items():
            p = root / ".worktrees" / "w" / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        return root, root / ".worktrees" / "w"

    def test_a_worktree_uses_the_main_checkouts_config_and_standards(self):
        new = "standards:\n  kit: [testing/basics]\n"
        files = {".dev-kit/.gitignore": "*\n", ".dev-kit/config.yml": new, ".dev-kit/standards/ui/new.md": standard("ui/new")}
        root, tree = self.worktree(files, {".dev-kit/.gitignore": "*\n", ".dev-kit/config.yml": "standards:\n  kit: [review/finding-quality]\n",
                                           ".dev-kit/standards/ui/old.md": standard("ui/old")})
        out = self.run_list(tree)
        self.assertEqual(self.ids(out), ["ui/new", "testing/basics"])
        path = pathlib.Path(out.splitlines()[1].split("\t")[0])
        self.assertTrue(path.is_absolute() and path.is_file(), out)
        self.assertIn("of this worktree is an old copy: use ", out)
        (tree / ".dev-kit" / "config.yml").write_text(new, encoding="utf-8")
        self.assertNotIn("old copy", self.run_list(tree))

    def test_a_worktree_without_dev_kit_folder(self):
        _, tree = self.worktree({".dev-kit/.gitignore": "*\n", ".dev-kit/config.yml": "standards:\n  kit: [testing/basics]\n"})
        self.assertEqual(self.ids(self.run_list(tree)), ["testing/basics"])

    def test_a_worktree_keeps_its_own_when_git_tracks_the_config(self):
        root, tree = self.worktree({".dev-kit/config.yml": "standards:\n  kit: [testing/basics]\n"})
        (root / ".dev-kit" / "config.yml").write_text("standards:\n  kit: [review/finding-quality]\n", encoding="utf-8")
        self.assertEqual(self.ids(self.run_list(tree)), ["testing/basics"])

    def test_kit_inline_list_and_order(self):
        root = self.repo({".dev-kit/config.yml": "standards:\n  kit: [review/finding-quality, testing/basics]   # ids\n  team: \"\"\n  disable: []\n",
                          ".dev-kit/standards/ui/table.md": standard("ui/table")})
        out = self.run_list(root)
        self.assertEqual(self.ids(out), ["ui/table", "review/finding-quality", "testing/basics"])
        self.assertIn(str(KIT / "standards" / "testing" / "basics.md"), out)

    def test_block_lists_team_and_disable(self):
        root = self.repo({".dev-kit/config.yml": "base_branch: main\nstandards:\n  kit:\n    - review/finding-quality\n    - coding/review-basics\n"
                                                 "  team: team-std\n  disable:\n    - coding/review-basics\n    - ui/table#U1\ncommands:\n  test: make\n",
                          "team-std/data/migrations.md": standard("data/migrations"),
                          ".dev-kit/standards/ui/table.md": standard("ui/table")})
        out = self.run_list(root)
        self.assertEqual(self.ids(out), ["ui/table", "data/migrations", "review/finding-quality"])
        self.assertIn("skip item: ui/table#U1", out)
        self.assertNotIn("no file:", out)

    def test_applies_to_filters_given_paths(self):
        root = self.repo({".dev-kit/config.yml": "standards:\n  kit: [review/finding-quality]\n",
                          ".dev-kit/standards/ui/table.md": standard("ui/table", '"src/views/**/*.tsx"'),
                          ".dev-kit/standards/data/mig.md": standard("data/mig", '"src/db/**", "migrations/*.ts"')})
        self.assertEqual(self.ids(self.run_list(root, "src/views/drugs/index.tsx")), ["ui/table", "review/finding-quality"])
        self.assertEqual(self.ids(self.run_list(root, "migrations/1-add.ts", "README.md")), ["data/mig", "review/finding-quality"])
        out = self.run_list(root, "README.md")
        self.assertEqual(self.ids(out), ["review/finding-quality"])
        self.assertIn("2 more do not apply", out)

    def test_diff_uses_changed_and_new_files(self):
        root = self.repo({".dev-kit/standards/ui/table.md": standard("ui/table", '"src/views/**"'),
                          ".dev-kit/standards/data/mig.md": standard("data/mig", '"migrations/**"'),
                          "README.md": "x\n"})
        def git(*a):
            subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=root, check=True, capture_output=True)
        git("add", "README.md")
        git("commit", "-q", "-m", "init")
        git("switch", "-q", "-c", "feat")
        (root / "src/views").mkdir(parents=True)
        (root / "src/views/a.tsx").write_text("x\n")
        self.assertEqual(self.ids(self.run_list(root, "--diff", "main")), ["ui/table"])

    def test_missing_ids_are_named(self):
        root = self.repo({".dev-kit/config.yml": "standards:\n  kit: [coding/gone]\n  team: no-such-dir\n  disable: [ui/old#U2]\n"})
        out = self.run_list(root)
        self.assertIn("no file: standards.kit: coding/gone", out)
        self.assertIn("no file: standards.disable: ui/old#U2", out)
        self.assertIn("no file: standards.team: no-such-dir", out)
        self.assertIn("# none", out)


    def kit_version(self):
        return json.loads((KIT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]

    def test_note_when_config_older_or_unversioned(self):
        root = self.repo({".dev-kit/config.yml": "kit_version: \"1.0.0\"\nstandards:\n  kit: []\n"})
        self.assertIn("note: .dev-kit/config.yml was written by dev-kit 1.0.0", self.run_list(root))
        root = self.repo({".dev-kit/config.yml": "base_branch: main\nstandards:\n  kit: []\n"})
        self.assertIn("no kit_version", self.run_list(root))

    def test_note_when_config_has_only_the_board(self):
        out = self.run_list(self.repo({".dev-kit/config.yml": "ticket:\n  provider: azure\n  org: o\n  project: p\n"}))
        self.assertIn("has no dk:init settings", out)
        self.assertNotIn("older dev-kit", out)

    def test_no_note_when_config_current_or_absent(self):
        root = self.repo({".dev-kit/config.yml": f"kit_version: \"{self.kit_version()}\"   # set by dk:init\nstandards:\n  kit: []\n"})
        self.assertNotIn("note:", self.run_list(root))
        root = self.repo({".dev-kit/config.yml": "kit_version: 99.0.0\n"})
        self.assertNotIn("note:", self.run_list(root))
        root = self.repo({".dev-kit/standards/ui/table.md": standard("ui/table")})
        self.assertNotIn("note:", self.run_list(root))


if __name__ == "__main__":
    unittest.main()
