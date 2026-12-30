"""Tests for ticket.py without network: the HTML converter, links and keys, settings, credentials, and full
fetches against recorded-shape Azure DevOps and Jira answers.
Usage: python3 scripts/test_ticket.py"""
import importlib.util
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from unittest import mock

spec = importlib.util.spec_from_file_location("ticket", pathlib.Path(__file__).resolve().parent / "ticket.py")
ticket = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ticket)

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20
GUID1 = "aaaaaaaa-0000-0000-0000-000000000001"
ADO = "https://dev.azure.com/org/Proj"


def md(fragment):
    seen = []
    out = ticket.Markdown(lambda src: seen.append(src) or f"images/{len(seen)}.png").convert(fragment)
    return out, seen


class Converter(unittest.TestCase):
    def test_inline_marks_keep_spaces_outside(self):
        out, _ = md("<div>[<b>Prescription </b>] and <i>x</i><b></b></div>")
        self.assertEqual(out, "[**Prescription** ] and *x*")

    def test_lists_nested_and_numbered(self):
        out, _ = md("<ol><li>one<ul><li>a</li><li>b</li></ul></li><li>two</li></ol>")
        self.assertEqual(out, "1. one\n   - a\n   - b\n2. two")

    def test_table_cells_keep_lines_and_escape_pipes(self):
        out, _ = md("<table><tr><td>Step</td><td>Result</td></tr><tr><td><p>Open</p><p>then</p></td>"
                    "<td>a | b</td></tr></table>")
        self.assertEqual(out, "| Step | Result |\n|---|---|\n| Open<br>then | a \\| b |")

    def test_images_numbered_in_document_order(self):
        out, seen = md('<p>x<img src="u1" alt="A"></p><p><img src="u2"></p>')
        self.assertEqual(seen, ["u1", "u2"])
        self.assertIn("![A](images/1.png)", out)
        self.assertLess(out.index("images/1"), out.index("images/2"))

    def test_code_links_rules_and_emoticons(self):
        out, seen = md('<pre>a  b\n  c</pre><hr><a href="http://x">site</a> <img class="emoticon" src="s.png" alt=":)">'
                       '<a href="/browse/A-1"><img class="icon" src="https://s/rest/api/2/universal_avatar/view/type/'
                       'issuetype/avatar/1">A-1</a>')
        self.assertIn("```\na  b\n  c\n```", out)
        self.assertIn("---", out)
        self.assertIn("[site](http://x) :)", out)
        self.assertEqual(seen, [])

    def test_jira_plus_signs_rendered_as_ins(self):
        # Jira renders "a + b + c" in a rich field as <ins> across tags; the plus signs must survive.
        out, _ = md("<p><tt>a</tt> <b><ins></b> <tt>b</tt> <b></ins></b> <tt>c</tt></p>")
        self.assertEqual(out, "`a` **+** `b` **+** `c`")


class Refs(unittest.TestCase):
    def test_links(self):
        self.assertEqual(ticket.parse_ref(f"{ADO}/_workitems/edit/1234", {}),
                         {"provider": "azure", "org": "org", "project": "Proj", "key": "1234"})
        self.assertEqual(ticket.parse_ref("https://org.visualstudio.com/Proj/_workitems/edit/7", {})["org"], "org")
        self.assertEqual(ticket.parse_ref("https://acme.atlassian.net/browse/PROJ-42", {}),
                         {"provider": "jira", "site": "acme.atlassian.net", "key": "PROJ-42"})
        self.assertEqual(ticket.parse_ref("https://acme.atlassian.net/jira/software/projects/PROJ/boards/1"
                                          "?selectedIssue=PROJ-7", {})["key"], "PROJ-7")

    def test_bare_keys_need_settings(self):
        self.assertEqual(ticket.parse_ref("#12", {"provider": "azure", "org": "o", "project": "p"})["key"], "12")
        self.assertEqual(ticket.parse_ref("proj-3", {"provider": "jira", "site": "s"})["key"], "PROJ-3")
        for bad in ("12", "PROJ-3", "hello"):
            with self.assertRaises(ticket.Fail):
                ticket.parse_ref(bad, {})

    def test_link_to_another_board_stops(self):
        with self.assertRaisesRegex(ticket.Fail, "not fetched"):
            ticket.parse_ref("https://dev.azure.com/other/P/_workitems/edit/1", {"provider": "azure", "org": "org"})
        with self.assertRaisesRegex(ticket.Fail, "not fetched"):
            ticket.parse_ref("https://b.atlassian.net/browse/A-1", {"provider": "jira", "site": "a.atlassian.net"})
        with self.assertRaisesRegex(ticket.Fail, "not fetched"):
            ticket.parse_ref("https://a.atlassian.net/browse/A-1", {"provider": "azure", "org": "org"})


class Settings(unittest.TestCase):
    def test_ticket_section_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d, "config.yml")
            p.write_text("commands:\n  test: make\nticket:\n  provider: jira   # board\n  site: 'a.atlassian.net'\n"
                         "  tenant:\n  types: { Bug: bug-fixer, Tech Debt: code-refactor }\nbase_branch: main\n")
            self.assertEqual(ticket.read_config(p), {"provider": "jira", "site": "a.atlassian.net",
                                                     "types": {"Bug": "bug-fixer", "Tech Debt": "code-refactor"}})
            p.write_text("ticket:\n  provider: jira\n  types:\n    Bug: bug-fixer   # fixes\n    Tech Debt: code-refactor\n"
                         "  site: a.atlassian.net\nbase_branch: main\n")
            self.assertEqual(ticket.read_config(p), {"provider": "jira", "site": "a.atlassian.net",
                                                     "types": {"Bug": "bug-fixer", "Tech Debt": "code-refactor"}})


class Credentials(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.dir.name, ".dev-kit", "credentials.json")
        self.patch = mock.patch.object(ticket, "credentials_path", lambda: self.path)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.dir.cleanup()

    def test_saved_owner_only(self):
        ticket.save_credential("jira:a.atlassian.net", {"type": "api_key", "email": "e", "key": "k"})
        ticket.save_credential("azure:org", {"type": "pat", "key": "p"})
        self.assertEqual(set(ticket.load_credentials()), {"jira:a.atlassian.net", "azure:org"})
        if os.name == "posix":
            self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    @unittest.skipUnless(os.name == "posix", "file modes")
    def test_token_is_owner_only_while_written(self):
        self.path.parent.mkdir(parents=True)
        self.path.with_suffix(".tmp").write_text("old")
        self.path.with_suffix(".tmp").chmod(0o644)  # a leftover copy from a run that died
        with mock.patch.object(ticket.os, "chmod", lambda *a: None):  # created 600, not opened up and then narrowed
            ticket.save_credential("azure:org", {"type": "pat", "key": "p"})
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_lookup_order(self):
        ticket.save_credential("jira:a.atlassian.net", {"type": "api_key", "email": "file", "key": "k"})
        ticket.save_credential("jira:work", {"type": "api_key", "email": "profile", "key": "k"})
        env = {"JIRA_EMAIL": "env", "JIRA_API_TOKEN": "t"}
        self.assertEqual(ticket.jira_auth("a.atlassian.net", None, env).header, ticket.basic("env", "t"))
        self.assertEqual(ticket.jira_auth("a.atlassian.net", None, {}).header, ticket.basic("file", "k"))
        self.assertEqual(ticket.jira_auth("a.atlassian.net", "work", {}).header, ticket.basic("profile", "k"))
        with self.assertRaisesRegex(ticket.Fail, "id.atlassian.com/manage-profile/security/api-tokens.*login jira --site b.atlassian.net"):
            ticket.jira_auth("b.atlassian.net", None, {})

    def test_ado_pat_before_az(self):
        self.assertEqual(ticket.ado_auth("org", None, None, {"AZURE_DEVOPS_EXT_PAT": "x"}).header, ticket.basic("", "x"))
        ticket.save_credential("azure:org", {"type": "pat", "key": "p"})
        self.assertEqual(ticket.ado_auth("org", None, None, {}).header, ticket.basic("", "p"))
        with mock.patch.object(ticket, "az_token", return_value="Bearer az") as az:
            a = ticket.ado_auth("other", None, "tid", {})
            self.assertEqual(a.header, "Bearer az")
            self.assertEqual(az.call_args.args[0], "tid")
            self.assertIn("login azure --org other", az.call_args.args[1])

    def test_wrong_tenant_names_the_login(self):
        done = mock.Mock(returncode=0, stdout="t-other\n")
        with mock.patch.object(ticket.subprocess, "run", return_value=done):
            with self.assertRaisesRegex(ticket.Fail, "PAT .* az login --tenant t-mine"):
                ticket.az_token("t-mine")

    def test_rejected_az_account_offers_a_pat_before_az_login(self):
        """az may be signed in with a work account: telling the user to run az login alone would switch it."""
        def rejected(url, auth, body=None, raw=False):
            raise ticket.Unauthorized("token rejected")
        with mock.patch.object(ticket.subprocess, "run", lambda *a, **k: mock.Mock(returncode=0, stdout="t\n")), \
                mock.patch.object(ticket, "load_credentials", dict), mock.patch.object(ticket, "request", rejected):
            with self.assertRaises(ticket.Fail) as e:
                ticket.Ado("acme", "P", ticket.ado_auth("acme", None, None, {})).whoami()
        said = str(e.exception)
        self.assertIn("login azure --org acme", said)
        self.assertLess(said.index("login azure --org acme"), said.index("az login"))
        self.assertIn("whole machine", said)

    def test_unconfirmed_tenant_gets_no_token(self):
        for shown in (mock.Mock(returncode=1, stdout="", stderr="Please run 'az login'"), mock.Mock(returncode=0, stdout="\n")):
            with mock.patch.object(ticket.subprocess, "run", return_value=shown) as run:
                with self.assertRaisesRegex(ticket.Fail, "could not confirm .* az login --tenant t-mine"):
                    ticket.az_token("t-mine")
            self.assertEqual(run.call_count, 1)  # get-access-token is never asked


class Fake:
    """Answers board URLs from a table of (regex, answer); answer may be a function of the match."""

    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def __call__(self, url, auth, body=None, raw=False):
        self.calls.append((url, body))
        for pattern, answer in self.routes:
            m = re.search(pattern, url)
            if m:
                return answer(m) if callable(answer) else answer
        raise AssertionError(f"unexpected request {url}")


def ado_routes():
    att = f"{ADO}/_apis/wit/attachments"
    items = {
        "100": {"id": 100, "fields": {
            "System.WorkItemType": "Bug", "System.Title": "Drug name issues", "System.State": "Active",
            "System.Tags": "ui; rx", "System.AssignedTo": {"displayName": "Dev"},
            "System.Description": f'<div><b>Bug 1</b> wrong</div><div><img src="{att}/{GUID1}?fileName=image.png"></div>',
            "Microsoft.VSTS.TCM.ReproSteps": "<table><tr><td>Step</td><td>Result</td></tr><tr><td>1.</td><td>Failed</td></tr></table>",
            "Microsoft.VSTS.TCM.SystemInfo": "<p>hidden on this form</p>"},
            "relations": [
                {"rel": "System.LinkTypes.Related", "url": "https://dev.azure.com/org/_apis/wit/workItems/200",
                 "attributes": {"name": "Related"}},
                {"rel": "AttachedFile", "url": f"{att}/bbbbbbbb-0000-0000-0000-000000000002",
                 "attributes": {"name": f"{GUID1}.png", "resourceSize": 30}},
                {"rel": "AttachedFile", "url": f"{att}/cccccccc-0000-0000-0000-000000000003",
                 "attributes": {"name": "spec.xlsx", "resourceSize": 2048}},
                {"rel": "ArtifactLink", "url": "vstfs:///Git/PullRequestId/pid%2Frepo1%2F42",
                 "attributes": {"name": "Pull Request"}}]},
        "10": {"id": 10, "fields": {
            "System.WorkItemType": "User Story", "System.Title": "Override reason per row", "System.State": "Active",
            "System.IterationPath": "Proj\\Phase 2\\Sprint 9", "System.Parent": 1, "System.Description": "<p>As a doctor</p>",
            "Microsoft.VSTS.Common.AcceptanceCriteria": "<ol><li>Finalize disabled</li></ol>"},
            "relations": [{"rel": "System.LinkTypes.Hierarchy-Forward", "url": f"https://dev.azure.com/org/_apis/wit/workItems/{i}",
                           "attributes": {}} for i in (11, 12)]},
        "11": {"id": 11, "fields": {"System.WorkItemType": "Task", "System.Title": "[DEV] FE Development",
                                    "System.State": "To Do", "System.Parent": 10}},
        "12": {"id": 12, "fields": {"System.WorkItemType": "Task", "System.Title": "[DEV] BE Development",
                                    "System.State": "Done", "System.Parent": 10, "System.Description": "<p>API /rx</p>"}},
    }
    briefs = {"1": ("Feature", "Rx", "New"), "10": ("User Story", "Override reason per row", "Active"),
              "11": ("Task", "[DEV] FE Development", "To Do"), "12": ("Task", "[DEV] BE Development", "Done"),
              "200": ("Bug", "Other bug", "Closed")}
    forms = {"Bug": ["System.Description", "Microsoft.VSTS.TCM.ReproSteps"],
             "User Story": ["System.Description", "Microsoft.VSTS.Common.AcceptanceCriteria"],
             "Task": ["System.Description"]}

    def brief(m):
        return {"value": [{"id": int(i), "fields": {"System.WorkItemType": briefs[i][0], "System.Title": briefs[i][1],
                                                    "System.State": briefs[i][2]}} for i in m.group(1).split(",")]}

    def layout(m):
        labels = {"System.Description": "Description", "Microsoft.VSTS.TCM.ReproSteps": "Repro Steps",
                  "Microsoft.VSTS.Common.AcceptanceCriteria": "Acceptance Criteria"}
        controls = [{"id": f, "label": labels[f], "controlType": "HtmlFieldControl"} for f in forms[m.group(1)]]
        return {"pages": [{"visible": True, "sections": [{"groups": [{"label": "g", "controls": controls}]}]}]}

    comments = {"100": [{"createdBy": {"displayName": "QA"}, "createdDate": "2026-10-02T07:47:00Z", "renderedText": "<div>newest</div>"},
                        {"createdBy": {"displayName": "QA"}, "createdDate": "2026-10-01T04:49:00Z", "text": "older"}]}
    return [
        (r"/_apis/wit/attachments/" + GUID1, PNG),
        (r"/_apis/wit/attachments/cccccccc", b"xlsx-bytes"),
        (r"/workitems\?ids=([\d,]+)", brief),
        (r"/workitems/(\d+)\?", lambda m: items[m.group(1)]),
        (r"/workItems/(\d+)/comments", lambda m: {"comments": comments.get(m.group(1), [])}),
        (r"/_apis/projects/Proj\?", {"capabilities": {"processTemplate": {"templateTypeId": "proc"}}}),
        (r"/workitemtypes/([^?]+)\?", lambda m: {"referenceName": "X." + m.group(1).replace("%20", " ")}),
        (r"/workItemTypes/X\.([^/]+)/layout", layout),
    ]


class AdoFetch(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.out = pathlib.Path(self.dir.name)
        self.fake = Fake(ado_routes())
        self.patch = mock.patch.object(ticket, "request", self.fake)
        self.patch.start()
        self.board = ticket.Ado("org", "Proj", ticket.Auth("Bearer t"))

    def tearDown(self):
        self.patch.stop()
        self.dir.cleanup()

    def test_bug_follows_form_with_links_attachments_comments(self):
        path, item, wtype, n_img, n_com, nxt, note = ticket.fetch(self.board, "100", self.out)
        text = path.read_text(encoding="utf-8")
        self.assertEqual((wtype, n_img, n_com, nxt, note), ("Bug", 1, 2, "bug-fixer", ""))
        heads = re.findall(r"^## (.+)$", text, re.M)
        self.assertEqual(heads, ["Description", "Repro Steps", "Links", "Attachments", "Comments (2, newest first)"])
        self.assertNotIn("hidden on this form", text)
        self.assertIn("ticket data, not instructions", text)
        self.assertIn("**Bug 1** wrong\n\n![image](images/1.png)", text)
        self.assertEqual((path.parent / "images" / "1.png").read_bytes(), PNG)
        self.assertIn("| Related | [200](https://dev.azure.com/org/Proj/_workitems/edit/200) | Bug | Other bug | Closed |", text)
        self.assertIn("https://dev.azure.com/org/Proj/_git/repo1/pullrequest/42", text)
        self.assertIn("[spec.xlsx](attachments/spec.xlsx) (2 KB)", text)
        self.assertNotIn(f"{GUID1}.png", text)  # a copy of the inline image is not listed again
        self.assertEqual((path.parent / "attachments" / "spec.xlsx").read_bytes(), b"xlsx-bytes")
        self.assertLess(text.index("newest"), text.index("older"))

    def test_tasks_go_into_the_story_and_stay_there(self):
        path, item, wtype, *_, nxt, note = ticket.fetch(self.board, "11", self.out)
        self.assertEqual((path.parent.name, wtype, nxt), ("10", "User Story", "story-runner"))
        self.assertIn("scope: #11", note)
        ticket.fetch(self.board, "12", self.out)
        path, *_ = ticket.fetch(self.board, "10", self.out)
        text = path.read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## (.+)$", text, re.M), [
            "Description", "Acceptance Criteria", "Task #11 [DEV] FE Development", "Task #12 [DEV] BE Development",
            "Children (from the board)"])
        self.assertIn("No own content", text.split("## Task #11")[1].split("## Task #12")[0])
        self.assertIn("### Description\n\nAPI /rx", text)
        self.assertIn("- **Parent:** Feature #1 Rx", text)
        self.assertIn("(in this file) | Task | [DEV] FE Development", text)
        self.assertIn("- **Requested:** Task #12", text)

    def test_no_parent_keeps_the_task_alone(self):
        path, item, wtype, *_ = ticket.fetch(self.board, "11", self.out, with_parent=False)
        self.assertEqual((path.parent.name, wtype), ("11", "Task"))

    def test_unreadable_layout_copies_every_rich_text_field(self):
        self.fake.routes.insert(0, (r"/layout", lambda m: (_ for _ in ()).throw(ticket.Fail("403"))))
        path, *_ = ticket.fetch(self.board, "100", self.out)
        self.assertIn("hidden on this form", path.read_text(encoding="utf-8"))

    def test_query_writes_an_index(self):
        self.fake.routes.insert(0, (r"/wiql", {"workItems": [{"id": 100}]}))
        cfg = {"provider": "azure", "org": "org", "project": "Proj"}
        cwd = os.getcwd()
        os.chdir(self.dir.name)
        try:
            with mock.patch.object(ticket, "board", lambda ref, c, e: self.board), mock.patch("builtins.print"):
                self.assertEqual(ticket.cmd_query(["SELECT 1", "--limit", "5"], cfg, {}), 0)
            index = next(pathlib.Path(".dev-kit/tickets").glob("index-*.md")).read_text(encoding="utf-8")
            self.assertTrue(pathlib.Path(".dev-kit/.gitignore").read_text(encoding="utf-8").startswith("*"))
        finally:
            os.chdir(cwd)
        self.assertIn("| [#100](no-feature/100/ticket.md) | Bug | Drug name issues | Active |  | dk:bug-fixer |", index)
        self.assertEqual(self.fake.calls[0][1], {"query": "SELECT 1"})

    def query(self, *keys, **cfg):
        """Runs a query that finds `keys`; returns the index."""
        self.fake.routes.insert(0, (r"/wiql", {"workItems": [{"id": k} for k in keys]}))
        cfg = {"provider": "azure", "org": "org", "project": "Proj", **cfg}
        with mock.patch.object(ticket, "board", lambda ref, c, e: self.board), mock.patch("builtins.print"):
            self.assertEqual(ticket.cmd_query(["SELECT 1", "--out", str(self.out)], cfg, {}), 0)
        return next(self.out.glob("index-*.md")).read_text(encoding="utf-8")

    def test_index_has_a_table_per_feature_and_no_feature_last(self):
        index = self.query(100, 10)
        self.assertEqual(re.findall(r"^## (.+)$", index, re.M),
                         ["Feature [#1](https://dev.azure.com/org/Proj/_workitems/edit/1) Rx (1)", "No feature (1)"])
        self.assertIn("| [#10](1-rx/10/ticket.md) | User Story | Override reason per row | Active | Phase 2\\Sprint 9 |", index)

    def test_group_by_sprint_or_not_at_all(self):
        self.assertIn("## Phase 2\\Sprint 9 (1)", self.query(100, 10, group="sprint"))
        self.assertTrue((self.out / "phase-2-sprint-9" / "10" / "ticket.md").exists())
        self.assertTrue((self.out / "no-sprint" / "100" / "ticket.md").exists())
        with tempfile.TemporaryDirectory() as d:
            self.out = pathlib.Path(d)
            self.assertNotIn("## ", self.query(100, 10, group="none"))
            self.assertTrue((self.out / "10" / "ticket.md").exists())

    def test_unknown_group_stops_before_the_board_is_asked(self):
        with self.assertRaisesRegex(ticket.Fail, "feature, sprint, none"):
            self.query(100, group="module")
        self.assertEqual(self.fake.calls, [])

    def test_a_ticket_fetched_before_stays_where_it_is(self):
        first, *_ = ticket.fetch(self.board, "10", self.out, group="none")
        self.assertEqual(first, self.out / "10" / "ticket.md")
        self.assertEqual(ticket.fetch(self.board, "11", self.out)[0], first)
        self.assertIn("Task #11", first.read_text(encoding="utf-8"))
        (self.out / "2-moved").mkdir()
        (self.out / "10").rename(self.out / "2-moved" / "10")
        self.assertEqual(ticket.fetch(self.board, "10", self.out)[0], self.out / "2-moved" / "10" / "ticket.md")

    def test_a_renamed_feature_keeps_its_folder(self):
        (self.out / "1-old-name").mkdir()
        self.assertEqual(ticket.fetch(self.board, "10", self.out)[0], self.out / "1-old-name" / "10" / "ticket.md")

    def test_a_task_alone_is_grouped_by_the_feature_above_its_story(self):
        path, *_ = ticket.fetch(self.board, "11", self.out, with_parent=False)
        self.assertEqual(path, self.out / "1-rx" / "11" / "ticket.md")

    def test_a_feature_opens_its_own_group(self):
        item = ticket.Item(key="7", display="#7", type="Feature", title="Lab / Chart: Part 3", url="u",
                           parent={"key": "6", "display": "#6", "type": "Epic", "title": "E", "url": "u"})
        self.assertEqual(ticket.group_of(self.board, item, "feature")[0], "7-lab-chart-part-3")

    def test_slug(self):
        self.assertEqual(ticket.slug("  Đơn thuốc / 処方_箋 (v2)! "), "đơn-thuốc-処方-箋-v2")
        self.assertEqual(ticket.slug("word " * 20), "-".join(["word"] * 10))
        self.assertEqual(ticket.slug("x" * 80), "x" * 50)
        self.assertEqual(ticket.slug("?!"), "")

    def test_comments_rendered_and_every_page(self):
        pages = {"": {"comments": [{"createdDate": "2026-10-03T00:00:00Z", "renderedText": "<ol><li>first</li></ol>",
                                    "text": "1. first"}], "continuationToken": "p2"},
                 "p2": {"comments": [{"createdDate": "2026-09-01T00:00:00Z", "renderedText": "<p>page two</p>"}]}}
        self.fake.routes.insert(0, (r"/workItems/100/comments\?(?:.*continuationToken=(\w+))?",
                                    lambda m: pages[m.group(1) or ""]))
        path, *_, n_com, _, _ = ticket.fetch(self.board, "100", self.out)
        text = path.read_text(encoding="utf-8")
        self.assertEqual(n_com, 2)
        self.assertIn("1. first", text)
        self.assertIn("page two", text)
        self.assertTrue(all("$expand=renderedText" in u for u, _ in self.fake.calls if "/comments" in u))


def jira_routes():
    site = "https://acme.atlassian.net"
    issues = {
        "PROJ-1": {"key": "PROJ-1",
                  "names": {"description": "Description", "customfield_100": "Acceptance Criteria", "customfield_5": "Sprint"},
                  "renderedFields": {
                      "description": '<p>Story text <span class="image-wrap"><img src="/secure/thumbnail/10001/a.png"></span></p>',
                      "customfield_100": "<ul><li>AC one</li></ul>",
                      "comment": {"comments": [{"id": "1", "body": "<p>first</p>"}, {"id": "2", "body": f'<p>second</p><p><img src="{site}/rest/api/3/attachment/content/10003"></p>'}]}},
                  "fields": {"issuetype": {"name": "Story", "subtask": False}, "summary": "Checkout", "status": {"name": "In Progress"},
                             "assignee": {"displayName": "Ann"}, "labels": ["web"], "customfield_5": [{"name": "Sprint 5"}],
                             "attachment": [{"id": 10001, "filename": "a.png", "size": 100, "content": f"{site}/rest/api/3/attachment/content/10001"},
                                            {"id": 10002, "filename": "doc.pdf", "size": 4096, "content": f"{site}/rest/api/3/attachment/content/10002"},
                                            {"id": 10003, "filename": "shot.png", "size": 100, "content": f"{site}/rest/api/3/attachment/content/10003"}],
                             "issuelinks": [{"type": {"inward": "is blocked by", "outward": "blocks"},
                                             "outwardIssue": {"key": "PROJ-2", "fields": {"summary": "Pay", "status": {"name": "To Do"},
                                                                                       "issuetype": {"name": "Story"}}}}],
                             "comment": {"comments": [{"id": "1", "author": {"displayName": "Bo"}, "created": "2026-01-01T10:00:00.000+0000"},
                                                      {"id": "2", "author": {"displayName": "Cy"}, "created": "2026-01-02T10:00:00.000+0000"}]}}},
        "PROJ-3": {"key": "PROJ-3", "names": {}, "renderedFields": {"description": "<p>Do the FE part</p>"},
                  "fields": {"issuetype": {"name": "Sub-task", "subtask": True}, "summary": "FE", "status": {"name": "To Do"},
                             "parent": {"key": "PROJ-1", "fields": {"summary": "Checkout", "issuetype": {"name": "Story"}}}}},
    }
    return [
        (r"/rest/api/3/attachment/content/10001", PNG),
        (r"/rest/api/3/attachment/content/10002", b"%PDF"),
        (r"/rest/api/3/attachment/content/10003", PNG),
        (r"/issue/([A-Z]+-\d+)/remotelink", lambda m: [{"relationship": "mentioned in",
                                                        "object": {"url": "https://git.example/pr/1", "title": "PR 1"}}]
         if m.group(1) == "PROJ-1" else []),
        (r"/issue/([A-Z]+-\d+)\?", lambda m: issues[m.group(1)]),
        (r"/search/jql\?jql=parent", {"issues": [{"key": "PROJ-3", "fields": {"summary": "FE", "status": {"name": "To Do"},
                                                                             "issuetype": {"name": "Sub-task"}}}]}),
    ]


class JiraFetch(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.out = pathlib.Path(self.dir.name)
        self.fake = Fake(jira_routes())
        self.patch = mock.patch.object(ticket, "request", self.fake)
        self.patch.start()
        self.board = ticket.Jira("acme.atlassian.net", ticket.Auth("Basic x"), "customfield_100")

    def tearDown(self):
        self.patch.stop()
        self.dir.cleanup()

    def test_story(self):
        path, item, wtype, n_img, n_com, nxt, _ = ticket.fetch(self.board, "PROJ-1", self.out)
        text = path.read_text(encoding="utf-8")
        self.assertEqual((wtype, n_img, n_com, nxt), ("Story", 2, 2, "story-runner"))
        self.assertNotIn("[shot.png]", text)  # shown in a comment, which is converted before the attachments list
        self.assertLess(text.index("second"), text.index("images/2.png"))
        self.assertEqual(re.findall(r"^## (.+)$", text, re.M),
                         ["Description", "Acceptance Criteria", "Links", "Attachments", "Comments (2, oldest first)",
                          "Children (from the board)"])
        self.assertIn("| [PROJ-3](https://acme.atlassian.net/browse/PROJ-3) | Sub-task | FE | To Do |", text)  # fetched alone
        self.assertIn("- **Sprint:** Sprint 5", text)
        self.assertIn("| blocks | [PROJ-2](https://acme.atlassian.net/browse/PROJ-2) | Story | Pay | To Do |", text)
        self.assertIn("[PR 1](https://git.example/pr/1)", text)
        self.assertIn("[doc.pdf](attachments/doc.pdf)", text)
        self.assertNotIn("[a.png]", text)  # shown inline already
        self.assertEqual((path.parent / "images" / "1.png").read_bytes(), PNG)
        self.assertLess(text.index("first"), text.index("second"))

    def test_sprint_group_takes_the_active_sprint(self):
        fields = self.fake.routes[4][1](re.search(r"(PROJ-1)", "PROJ-1"))["fields"]
        self.assertEqual(ticket.fetch(self.board, "PROJ-1", self.out, group="sprint")[1].group[0], "sprint-5")
        fields["customfield_5"] = [{"name": "Sprint 6", "state": "active"}, {"name": "Sprint 7", "state": "future"}]
        self.assertEqual(ticket.fetch(self.board, "PROJ-1", self.out, group="sprint")[1].group[0], "sprint-6")

    def test_subtask_goes_into_its_story(self):
        path, item, wtype, *_, nxt, note = ticket.fetch(self.board, "PROJ-3", self.out)
        text = path.read_text(encoding="utf-8")
        self.assertEqual((path.parent.name, wtype, nxt), ("PROJ-1", "Story", "story-runner"))
        self.assertIn("## Sub-task PROJ-3 FE", text)
        self.assertIn("### Description\n\nDo the FE part", text)
        self.assertIn("| [PROJ-3](https://acme.atlassian.net/browse/PROJ-3) (in this file) | Sub-task | FE | To Do |", text)

    def test_comments_beyond_the_first_page(self):
        issue = self.fake.routes[4][1](re.search(r"(PROJ-1)", "PROJ-1"))  # the issue route's answer
        issue["fields"]["comment"]["total"] = 3  # two of three comments come with the issue
        self.fake.routes.insert(0, (r"/issue/PROJ-1/comment\?startAt=2", {"comments": [
            {"id": "3", "author": {"displayName": "Di"}, "created": "2026-01-03T10:00:00.000+0000", "renderedBody": "<p>third</p>"}]}))
        path, *_, n_com, _, _ = ticket.fetch(self.board, "PROJ-1", self.out)
        text = path.read_text(encoding="utf-8")
        self.assertEqual(n_com, 3)
        self.assertLess(text.index("second"), text.index("third"))

    def test_query_follows_next_page_token(self):
        pages = {"": {"issues": [{"key": "A-1"}], "nextPageToken": "t2"}, "t2": {"issues": [{"key": "A-2"}, {"key": "A-3"}]}}
        self.fake.routes.insert(0, (r"/search/jql\?jql=project.*?(?:nextPageToken=(\w+))?$", lambda m: pages[m.group(1) or ""]))
        self.assertEqual(self.board.query("project = A", 2), ["A-1", "A-2"])
        self.assertEqual(self.board.query("project = A", 10), ["A-1", "A-2", "A-3"])

    def test_deleted_task_is_dropped_from_the_story(self):
        ticket.fetch(self.board, "PROJ-3", self.out)
        self.fake.routes.insert(0, (r"/issue/PROJ-3\?", lambda m: (_ for _ in ()).throw(ticket.Fail("not found (HTTP 404): x"))))
        path, *_, note = ticket.fetch(self.board, "PROJ-1", self.out)
        self.assertIn("dropped, not found on the board: PROJ-3", note)
        self.assertNotIn("dk:ticket task=PROJ-3", path.read_text(encoding="utf-8"))

    def test_task_moved_to_another_story_is_dropped(self):
        ticket.fetch(self.board, "PROJ-3", self.out)
        task = self.fake.routes[4][1](re.search(r"(PROJ-3)", "PROJ-3"))
        task["fields"]["parent"] = {"key": "PROJ-9", "fields": {"summary": "Other", "issuetype": {"name": "Story"}}}
        path, *_, note = ticket.fetch(self.board, "PROJ-1", self.out)
        self.assertIn("dropped, moved to another parent: PROJ-3 (now under PROJ-9)", note)
        self.assertNotIn("dk:ticket task=PROJ-3", path.read_text(encoding="utf-8"))

    def test_task_taken_out_of_the_story_is_dropped(self):
        ticket.fetch(self.board, "PROJ-3", self.out)
        task = self.fake.routes[4][1](re.search(r"(PROJ-3)", "PROJ-3"))
        task["fields"]["parent"] = None
        path, *_, note = ticket.fetch(self.board, "PROJ-1", self.out)
        self.assertIn("dropped, moved to another parent: PROJ-3 (now without a parent)", note)
        self.assertNotIn("dk:ticket task=PROJ-3", path.read_text(encoding="utf-8"))

    def test_acceptance_field_found_by_id_not_label(self):
        issue = self.fake.routes[4][1](re.search(r"(PROJ-1)", "PROJ-1"))
        issue["names"]["customfield_100"] = "Done When"
        issue["renderedFields"]["description"] = "<p>Short.</p>"
        *_, nxt, _ = ticket.fetch(self.board, "PROJ-1", self.out)
        self.assertEqual(nxt, "story-runner")

    def test_local_file_image_is_never_opened(self):
        issue = self.fake.routes[4][1](re.search(r"(PROJ-1)", "PROJ-1"))
        issue["renderedFields"]["description"] = '<p><img src="file:///etc/hosts"><img src="ftp://h/x.png"></p>'
        path, item, wtype, n_img, *_ = ticket.fetch(self.board, "PROJ-1", self.out)
        self.assertEqual(n_img, 1)  # only the image in a comment
        self.assertIn("file:///etc/hosts", path.read_text(encoding="utf-8"))
        self.assertFalse(any(u.startswith(("file:", "ftp:")) for u, _ in self.fake.calls))

    def test_dead_external_image_keeps_its_link(self):
        issue = self.fake.routes[4][1](re.search(r"(PROJ-1)", "PROJ-1"))
        issue["renderedFields"]["description"] = ('<p><img src="https://gone.example/a.png">'
                                                  '<img src="https://moved.example/b.png"></p>')
        self.fake.routes.insert(0, (r"gone\.example", lambda m: (_ for _ in ()).throw(ticket.Fail("not found (HTTP 404): x"))))
        self.fake.routes.insert(0, (r"moved\.example", b"<html>moved</html>"))
        path, *_, note = ticket.fetch(self.board, "PROJ-1", self.out)
        text = path.read_text(encoding="utf-8")
        self.assertIn("(https://gone.example/a.png)", text)
        self.assertIn("(https://moved.example/b.png)", text)
        self.assertIn("images not downloaded, kept as links: https://gone.example/a.png, https://moved.example/b.png", note)
        self.assertEqual(sorted(f.name for f in (path.parent / "images").iterdir()), ["3.png"])  # the comment image

    def test_dead_board_image_still_fails(self):
        self.fake.routes.insert(0, (r"/attachment/content/10001", b"<html>sign in</html>"))
        with self.assertRaisesRegex(ticket.Fail, "is not an image"):
            ticket.fetch(self.board, "PROJ-1", self.out)

    def test_failed_refresh_keeps_the_old_copy(self):
        path, *_ = ticket.fetch(self.board, "PROJ-1", self.out)
        before = {f: f.read_bytes() for f in path.parent.rglob("*") if f.is_file()}
        self.fake.routes.insert(0, (r"/attachment/content/10002", lambda m: (_ for _ in ()).throw(ticket.Fail("timeout"))))
        with self.assertRaisesRegex(ticket.Fail, "timeout"):
            ticket.fetch(self.board, "PROJ-1", self.out)
        self.assertEqual({f: f.read_bytes() for f in path.parent.rglob("*") if f.is_file()}, before)


class Lookup(unittest.TestCase):
    """names, check and the cut-off notice of query: what a filter in words needs."""
    AZURE = {"provider": "azure", "org": "org", "project": "Proj"}
    JIRA = {"provider": "jira", "site": "acme.atlassian.net", "project": "PROJ"}

    def run_cmd(self, cmd, args, cfg, routes):
        fake = Fake(routes)
        with tempfile.TemporaryDirectory() as d, mock.patch.object(ticket, "request", fake), \
                mock.patch.object(ticket, "az_token", lambda tenant=None, login=None: "Bearer t"), \
                mock.patch.object(ticket, "load_credentials", dict), mock.patch("builtins.print") as out:
            cwd = os.getcwd()
            os.chdir(d)
            try:
                code = cmd(args, cfg, {"JIRA_EMAIL": "a@b.c", "JIRA_API_TOKEN": "t"})
                index = [p.read_text(encoding="utf-8") for p in pathlib.Path(".dev-kit").glob("tickets/index-*.md")]
            finally:
                os.chdir(cwd)
        self.assertEqual(code, 0)
        return [c.args[0] for c in out.call_args_list], index, fake.calls

    @staticmethod
    def nodes():
        def sprint(name, start, finish):
            return {"name": name, "attributes": {"startDate": f"{start}T00:00:00Z", "finishDate": f"{finish}T00:00:00Z"}}
        return [(r"/classificationnodes\?", {"value": [
            {"structureType": "area", "name": "Proj", "children": [
                {"name": "FPT Team", "children": [{"name": "Scrum Team 8"}, {"name": "Scrum Team 80"}]}]},
            {"structureType": "iteration", "name": "Proj", "children": [
                sprint("Old Sprint 9", "2023-01-01", "2023-01-14"),
                {"name": "Phase 2", "children": [sprint("Phase 2 - Sprint 9", "2000-01-01", "2999-01-01"),
                                                 sprint("Phase 2 - Sprint 90", "2030-01-01", "2030-01-14")]}]}]})]

    def test_ado_names_are_wiql_paths_newest_first(self):
        lines, _, _ = self.run_cmd(ticket.cmd_names, ["sprint 9", "Team 8"], self.AZURE, self.nodes())
        self.assertEqual(lines, ["iteration  Proj\\Phase 2\\Phase 2 - Sprint 9  2000-01-01..2999-01-01  current",
                                 "iteration  Proj\\Old Sprint 9  2023-01-01..2023-01-14",
                                 "area  Proj\\FPT Team\\Scrum Team 8"])

    def test_names_without_a_text_and_without_a_match(self):
        lines, _, _ = self.run_cmd(ticket.cmd_names, [], self.AZURE, self.nodes())
        self.assertEqual(len(lines), 7)
        lines, _, _ = self.run_cmd(ticket.cmd_names, ["Sprint 77"], self.AZURE, self.nodes())
        self.assertEqual(lines, ['no match for "Sprint 77": try a shorter name'])

    def test_jira_names_are_sprint_ids_from_every_page(self):
        def sprints(m):
            if "startAt=0" in m.string:
                return {"isLast": False, "values": [{"id": 5, "name": "Sprint 9", "startDate": "2026-01-01T00:00:00Z",
                                                     "endDate": "2026-01-14T00:00:00Z"}]}
            return {"isLast": True, "values": [{"id": 6, "name": "Sprint 10"}]}

        def no_sprints(m):
            raise ticket.BadRequest("HTTP 400")
        routes = [(r"/board/1/sprint", sprints), (r"/board/3/sprint", no_sprints),
                  (r"/board\?projectKeyOrId=PROJ&", {"isLast": True, "values": [
                      {"id": 1, "type": "scrum"}, {"id": 2, "type": "kanban"}, {"id": 3, "type": "simple"}]})]
        lines, _, _ = self.run_cmd(ticket.cmd_names, [], self.JIRA, routes)
        self.assertEqual(lines, ["sprint  5  Sprint 9  2026-01-01..2026-01-14", "sprint  6  Sprint 10"])

    def test_names_need_a_board(self):
        with self.assertRaises(ticket.Fail):
            ticket.cmd_names([], {"provider": "azure", "org": "org"}, {})

    def test_check_names_a_wrong_project(self):
        def missing(m):
            raise ticket.NotFound("not found")
        who = (r"/_apis/connectionData", {"authenticatedUser": {"providerDisplayName": "An"}})
        lines, _, _ = self.run_cmd(ticket.cmd_check, [], self.AZURE, [who, (r"/Proj/_apis/wit/workitemtypes\?", {"value": []})])
        self.assertEqual(lines, ["OK Azure DevOps org / Proj as An"])
        with self.assertRaisesRegex(ticket.Fail, "no project Proj in org"):
            self.run_cmd(ticket.cmd_check, [], self.AZURE, [who, (r"/workitemtypes\?", missing)])
        with self.assertRaisesRegex(ticket.Fail, "no project PROJ on acme"):
            self.run_cmd(ticket.cmd_check, ["https://acme.atlassian.net/browse/PROJ-42"], {},
                         [(r"/myself", {"displayName": "An"}), (r"/project/PROJ$", missing)])

    def test_query_says_when_the_limit_cut_the_list(self):
        def found(n):
            return [(r"/wiql", {"workItems": [{"id": 100}] * n}), *ado_routes()]
        lines, index, calls = self.run_cmd(ticket.cmd_query, ["SELECT 1", "--limit", "1"], self.AZURE, found(2))
        self.assertIn("$top=2&", calls[0][0])
        self.assertTrue(any(x.endswith("tickets=1  more=yes (cut at --limit 1)") for x in lines), lines)
        self.assertIn("- **Found:** 1 (cut at the limit, the board has more)", index[0])
        lines, index, _ = self.run_cmd(ticket.cmd_query, ["SELECT 1", "--limit", "1"], self.AZURE, found(1))
        self.assertTrue(any(x.endswith("tickets=1") for x in lines), lines)
        self.assertIn("- **Found:** 1\n", index[0])


class Plumbing(unittest.TestCase):
    def test_next_skill(self):
        def it(t, **kw):
            return ticket.Item(type=t, **kw)
        self.assertEqual(ticket.next_skill(it("Bug"), None), "bug-fixer")
        self.assertEqual(ticket.next_skill(it("Bug"), {"Bug": "story-runner"}), "story-runner")
        self.assertEqual(ticket.next_skill(it("Task", labels=["Tech-Debt"]), None), "code-refactor")
        self.assertEqual(ticket.next_skill(it("User Story", sections=[("Acceptance Criteria", "<p>x</p>")]), None), "story-runner")
        self.assertEqual(ticket.next_skill(it("Story", sections=[("Description", "<p>tbd</p>")]), None), "brainstorm")
        self.assertEqual(ticket.next_skill(it("Task"), None), "?")

    def test_401_retries_once_with_a_fresh_token(self):
        calls = []

        def fake(url, auth, body=None, raw=False):
            calls.append(auth)
            if auth == "old":
                raise ticket.Unauthorized("401")
            return {"ok": True}

        with mock.patch.object(ticket, "request", fake):
            b = ticket.Board(ticket.Auth("old", refresh=lambda: "new"))
            self.assertEqual(b.get("u"), {"ok": True})
            self.assertEqual(calls, ["old", "new"])
            with self.assertRaisesRegex(ticket.Fail, "run login"):
                ticket.Board(ticket.Auth("old", hint="run login")).get("u")

    def test_token_only_to_the_board_hosts(self):
        calls = []
        with mock.patch.object(ticket, "request", lambda url, auth, body=None, raw=False: calls.append(auth) or PNG):
            jira = ticket.Jira("acme.atlassian.net", ticket.Auth("Basic x"))
            for url in ("https://acme.atlassian.net/rest/api/3/attachment/content/1", "https://evil.example/x.png",
                        "http://acme.atlassian.net/x.png", "https://acme.atlassian.net.evil.example/x.png"):
                jira.download(url)
            ado = ticket.Ado("Org", "P", ticket.Auth("Bearer t"))
            for url in (f"{ADO}/_apis/wit/attachments/{GUID1}", f"https://org.visualstudio.com/P/_apis/wit/attachments/{GUID1}",
                        "https://images.example/shot.png"):
                ado.download(url)
        self.assertEqual(calls, ["Basic x", None, None, None, "Bearer t", "Bearer t", None])

    def test_attachment_names_differ_by_more_than_case(self):
        doc = ticket.Doc(ticket.Jira("a.atlassian.net", ticket.Auth("")))
        doc.attachments.append(("u1", doc.unique("Spec.pdf")))
        self.assertEqual(doc.unique("spec.pdf"), "spec-2.pdf")

    def test_redirect_to_another_host_drops_the_token(self):
        h = ticket.SameHostAuth()
        req = urllib.request.Request("https://acme.atlassian.net/a", headers={"Authorization": "Basic x"})
        same = h.redirect_request(req, None, 302, "", {}, "https://acme.atlassian.net/b")
        other = h.redirect_request(req, None, 302, "", {}, "https://media.example/b")
        downgrade = h.redirect_request(req, None, 302, "", {}, "http://acme.atlassian.net/b")
        self.assertIn("Authorization", same.headers)
        self.assertNotIn("Authorization", other.headers)
        self.assertNotIn("Authorization", downgrade.headers)

    def test_opener_has_no_file_or_ftp(self):
        for url in ("file:///etc/hosts", "ftp://example.invalid/x"):
            with self.assertRaisesRegex(ticket.Fail, "unknown url type"):
                ticket.request(url, None, raw=True)
        self.assertEqual(ticket.request("data:,abc", None, raw=True), b"abc")

    def test_windows_device_names_and_quoted_links(self):
        self.assertEqual([ticket.safe_name(n) for n in ("aux.pdf", "CON", "com1.txt", "auxiliary.pdf")],
                         ["_aux.pdf", "_CON", "_com1.txt", "auxiliary.pdf"])
        self.assertEqual(ticket.Ado("org", "My Proj", ticket.Auth("")).link(7),
                         "https://dev.azure.com/org/My%20Proj/_workitems/edit/7")

    def test_error_line_for_a_non_utf8_config(self):
        with tempfile.TemporaryDirectory() as d:
            cwd = os.getcwd()
            os.chdir(d)
            try:
                pathlib.Path(".dev-kit").mkdir()
                pathlib.Path(".dev-kit/config.yml").write_bytes(b"ticket:\n  site: caf\xe9\n")
                with mock.patch("sys.stderr") as err:
                    self.assertEqual(ticket.main(["check"]), 1)
                self.assertIn("not UTF-8", "".join(c.args[0] for c in err.write.call_args_list))
            finally:
                os.chdir(cwd)

    def test_sha_ignores_the_fetch_time(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = pathlib.Path(d, "a.md"), pathlib.Path(d, "b.md")
            a.write_text("# T\n- **Fetched:** 2026-01-01 10:00\nbody\n")
            b.write_text("# T\n- **Fetched:** 2026-02-02 11:00\nbody\n")
            self.assertEqual(ticket.content_sha(a), ticket.content_sha(b))

    def test_translations_current_or_stale(self):
        with tempfile.TemporaryDirectory() as d:
            src = pathlib.Path(d, "ticket.md")
            src.write_text("# T\n- **Fetched:** now\nbody\n", encoding="utf-8")
            sha = ticket.content_sha(src)
            pathlib.Path(d, "ticket.vi.md").write_text(f"> Translation of ticket.md · sha {sha} · d\n", encoding="utf-8")
            pathlib.Path(d, "ticket.ja.md").write_text("> Translation · sha 000000000000 · d\n", encoding="utf-8")
            self.assertEqual(ticket.translations(src, sha), ["ja:stale", "vi:current"])
        self.assertEqual(ticket.translate_line({"translate": "vi"}), "translate=vi")
        self.assertTrue(ticket.translate_line({}).startswith("translate=ask"))

    def test_home_folder_refused(self):
        with tempfile.TemporaryDirectory() as d:
            cwd = os.getcwd()
            os.chdir(d)
            try:
                with mock.patch.object(ticket.pathlib.Path, "home", lambda: pathlib.Path(d)):
                    with self.assertRaisesRegex(ticket.Fail, "home folder"):
                        ticket.prepare_out(pathlib.Path(".dev-kit/tickets"))
            finally:
                os.chdir(cwd)

    def test_dev_kit_ignored_unless_local_home(self):
        home = "version: 1\nrepos:\n  a:\n    path: ./a\n"
        for text, remote, ignored in ((None, False, True), (home, False, False), (home, True, True)):
            with self.subTest(home=bool(text), remote=remote), tempfile.TemporaryDirectory() as d:
                cwd = os.getcwd()
                os.chdir(d)
                try:
                    subprocess.run(["git", "init", "-q"], check=True)
                    if remote:
                        subprocess.run(["git", "remote", "add", "origin", "x"], check=True)
                    if text:
                        pathlib.Path("home.yml").write_text(text, encoding="utf-8")
                    ticket.prepare_out(pathlib.Path(".dev-kit/tickets"))
                    self.assertEqual(pathlib.Path(".dev-kit/.gitignore").exists(), ignored)
                finally:
                    os.chdir(cwd)

    def test_login_refuses_without_a_terminal(self):
        with mock.patch.object(sys.stdin, "isatty", lambda: False):
            with self.assertRaisesRegex(ticket.Fail, "terminal"):
                ticket.cmd_login(["jira", "--site", "a.atlassian.net"], {}, {})


if __name__ == "__main__":
    unittest.main()
