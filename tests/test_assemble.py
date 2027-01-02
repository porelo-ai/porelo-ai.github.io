"""Tests for the site's build modules, run as `python -m unittest discover -s tests` from the repository's root."""

import http.server
import importlib.util
import os
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "build"))
import nav as navigation  # noqa: E402
import links  # noqa: E402
import pages as made  # noqa: E402
import sources  # noqa: E402
import yaml  # noqa: E402

# Not `import site`: that name is the standard library's, already loaded when the interpreter starts.
_SPEC = importlib.util.spec_from_file_location(
    "site_entry", os.path.join(os.path.dirname(__file__), "..", "build", "site.py"))
site = importlib.util.module_from_spec(_SPEC)
sys.modules["site_entry"] = site
_SPEC.loader.exec_module(site)

HEADER = "http.https://github.com/.extraheader"


def fetched_files(out):
    """A directory as build/fetch.sh fills it, with a word in each file's place."""
    into = os.path.join(out, "fetched")
    for file in ("mermaid/mermaid.min.js", "mermaid/LICENSE.txt", "fonts/inter/wght.css"):
        target = os.path.join(into, "site", file)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as write:
            write.write("fetched")
    return into


class GitTest(unittest.TestCase):

    def test_no_credential_the_callers_checkout_or_account_keeps_is_sent(self):
        # A checkout in a workflow keeps the job's token as this header, and it would go to every repository read.
        with tempfile.TemporaryDirectory() as checkout:
            subprocess.run(["git", "init", "-q", checkout], check=True)
            subprocess.run(["git", "-C", checkout, "config", HEADER, "AUTHORIZATION: basic theirs"], check=True)
            account = os.path.join(checkout, "account")
            with open(account, "w", encoding="utf-8") as file:
                file.write("[credential]\n\thelper = store\n")
            here = os.getcwd()
            os.chdir(checkout)
            try:
                with mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": account}):
                    applied = sources.git("config", "--list")
            finally:
                os.chdir(here)
        self.assertIn("http.lowspeedlimit=1024", applied)
        self.assertNotIn("extraheader", applied)
        self.assertNotIn("credential", applied)


    def test_a_repository_that_asks_for_a_credential_fails_at_once_and_gets_none(self):
        # A window that asks would hold the build until somebody came; a stored login would go to every repository.
        asked = []

        class Refusing(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                asked.append(self.headers.get("Authorization"))
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="a"')
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *_):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Refusing)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with tempfile.TemporaryDirectory() as home:
            shown = os.path.join(home, "shown")
            asking = os.path.join(home, "ask")
            with open(asking, "w", encoding="utf-8") as file:
                file.write(f"#!/bin/sh\ntouch '{shown}'\necho theirs\n")
            os.chmod(asking, 0o700)
            with open(os.path.join(home, ".netrc"), "w", encoding="utf-8") as file:
                file.write("machine 127.0.0.1 login theirs password theirs\n")
            theirs = {"HOME": home, "GIT_ASKPASS": asking, "SSH_ASKPASS": asking,
                      "GIT_CONFIG_PARAMETERS": "'http.extraheader'='Authorization: basic theirs'"}
            with mock.patch.dict(os.environ, theirs), self.assertRaises(subprocess.CalledProcessError):
                sources.git("ls-remote", f"http://127.0.0.1:{server.server_port}/a.git")
            self.assertFalse(os.path.exists(shown), "nobody is asked")
        self.assertTrue(asked)
        self.assertEqual(set(asked), {None})


class ProjectTest(unittest.TestCase):

    def read(self, name, text):
        """What the project's repository gives when it holds one file."""
        with tempfile.TemporaryDirectory() as central:
            with open(os.path.join(central, name), "w", encoding="utf-8") as file:
                file.write(text)
            for command in (["init", "-q"], ["add", name],
                            ["-c", "user.name=a", "-c", "user.email=a@example.org", "commit", "-q", "-m", "a"]):
                sources.git(*command, cwd=central)
            with mock.patch.object(sources, "PROJECT_URL", central):
                return sources.project_yml(None)

    def test_the_list_of_repositories_is_read_by_git_from_the_projects_repository(self):
        self.assertEqual(self.read("project.yml", "repositories: {core: {}}\n"), {"repositories": {"core": {}}})

    def test_a_project_file_missing_or_broken_stops_the_build_by_its_name(self):
        for name, text in (("other.yml", "a: b\n"), ("project.yml", "a: [\n"), ("project.yml", "\n")):
            with self.assertRaisesRegex(SystemExit, "porelo-project's project.yml"):
                self.read(name, text)

    def test_a_project_that_cannot_be_read_stops_the_build_by_its_name(self):
        with tempfile.TemporaryDirectory() as empty, mock.patch.object(sources, "PROJECT_URL", f"{empty}/none"):
            with self.assertRaisesRegex(SystemExit, "porelo-project.*could not be read: .+"):
                sources.project_yml(None)


class PartsTest(unittest.TestCase):

    def test_the_project_comes_last_and_its_repositories_in_their_order(self):
        # Decided: the project's own repository is organizational, of little interest to a user.
        project = {"project": {"description": "the project"},
                   "repositories": {
                       "core": {"central": "git@github.com:porelo-ai/porelo.git"},
                       "frontend": {"central": "git@github.com:porelo-ai/porelo-frontend.git"},
                       "site": {"central": "git@github.com:porelo-ai/porelo-ai.github.io.git"},
                       "buildtools": {"central": "git@github.com:porelo-ai/porelo-buildtools.git"}}}

        self.assertEqual([name for name, _, _ in sources.parts(project)],
                         ["core", "frontend", "buildtools", "porelo-project"])

    def test_each_repository_is_read_from_its_central_address_in_https_form(self):
        project = {"repositories": {"core": {"central": "git@github.com:porelo-ai/porelo.git"}}}

        self.assertEqual(dict((name, url) for name, url, _ in sources.parts(project))["core"],
                         "https://github.com/porelo-ai/porelo.git")

    def test_every_spelling_of_a_github_address_reads_as_one(self):
        for address in ("git@github.com:porelo-ai/porelo.git", "https://github.com/porelo-ai/porelo",
                        "https://github.com/porelo-ai/porelo.git/", "ssh://git@github.com/porelo-ai/porelo.git",
                        "ssh://git@github.com:22/porelo-ai/porelo", "Git@GitHub.com:Porelo-AI/Porelo.GIT"):
            self.assertEqual(sources.https(address), "https://github.com/porelo-ai/porelo.git", address)
        for address in ("git@gitlab.com:porelo-ai/porelo.git", "ssh://git@127.0.0.1:2222/acme/local.git", "", None):
            self.assertIsNone(sources.https(address), address)

    def test_the_site_itself_is_left_out_however_its_address_is_spelled(self):
        project = {"repositories": {"site": {"central": "git@github.com:Porelo-AI/Porelo-AI.github.io.git"}}}

        self.assertEqual([name for name, _, _ in sources.parts(project)], ["porelo-project"])

    def test_a_project_that_lists_no_repository_fails_the_build(self):
        # A key renamed or moved again would otherwise publish the project's own pages alone, green.
        for project in ({}, {"repositories": {}}, {"repositories": None}):
            with self.assertRaises(SystemExit, msg=str(project)):
                sources.parts(project)

    def test_a_listed_repository_with_no_github_address_fails_the_build(self):
        # A site built from none of its repositories stayed green for days when project.yml renamed its key.
        project = {"repositories": {"core": {"central": "git@github.com:porelo-ai/porelo.git"},
                                    "frontend": {"upstream": "git@github.com:porelo-ai/porelo-frontend.git"},
                                    "local": {"central": "ssh://git@127.0.0.1:2222/acme/local.git"}}}

        with self.assertRaises(SystemExit) as stopped:
            sources.parts(project)
        self.assertIn("frontend", str(stopped.exception.code))
        self.assertIn("local", str(stopped.exception.code))
        self.assertNotIn("core", str(stopped.exception.code))

    def test_the_project_row_says_what_the_repository_holds_not_what_porelo_is(self):
        # project.description describes Porelo itself; beside the project's repository it read as nonsense.
        project = {"project": {"description": "A hardened box an agent works in"},
                   "repositories": {"core": {"central": "git@github.com:porelo-ai/porelo.git"}}}

        description = dict((name, text) for name, _, text in sources.parts(project))["porelo-project"]

        self.assertNotIn("hardened box", description)
        self.assertIn("repositories", description)


class TablesTest(unittest.TestCase):
    """The tables beside the modules stop the build, naming file and key, instead of dropping an entry silently."""

    GROUPS = "- tab: a\n  members:\n    - {name: x, label: x, title: X}\n"
    WAYS_IN = "- {heading: h, title: t, page: p.md, what: w}\n"
    THEME = ("name: material\nfeatures: [a]\npalette:\n  - {media: m, scheme: s, toggle: {icon: i, name: n}}\n")

    def refused(self, reader, file, text):
        with tempfile.TemporaryDirectory() as out:
            path = os.path.join(out, file)
            with open(path, "w", encoding="utf-8") as table:
                table.write(text)
            with self.assertRaises(SystemExit) as stopped:
                reader(path)
        return str(stopped.exception.code)

    def test_a_table_that_is_right_is_read(self):
        # Guards the refusals below against a reader that refuses everything.
        with tempfile.TemporaryDirectory() as out:
            for reader, text in ((made.read_groups, self.GROUPS), (made.read_ways_in, self.WAYS_IN),
                                 (site.read_theme, self.THEME)):
                path = os.path.join(out, "table.yml")
                with open(path, "w", encoding="utf-8") as table:
                    table.write(text)
                self.assertTrue(reader(path))

    def test_a_group_may_name_its_own_address_and_nothing_else_is_optional(self):
        with tempfile.TemporaryDirectory() as out:
            path = os.path.join(out, "groups.yml")
            with open(path, "w", encoding="utf-8") as table:
                table.write("- tab: Tab\n  page: kept\n  members:\n"
                            "    - {name: x, label: X, title: X}\n    - {name: y, label: y, title: Y}\n"
                            "- tab: other\n  members:\n    - {name: z, label: z, title: Z}\n")
            self.assertEqual(made.read_pages(path), {"Tab": "kept"})
            self.assertEqual(made.read_groups(path)[1], ("other", [("z", "z", "Z")]))
        said = self.refused(made.read_groups, "groups.yml", self.GROUPS.replace("- tab: a", "- tab: a\n  page: [p]"))
        self.assertIn("groups.yml", said)
        self.assertIn("page", said)

    def test_a_key_that_is_missing_stops_the_build_naming_file_and_key(self):
        for reader, file, text, key in (
                (made.read_groups, "groups.yml", self.GROUPS.replace(", label: x", ""), "label"),
                (made.read_ways_in, "ways-in.yml", self.WAYS_IN.replace(", page: p.md", ""), "page"),
                (site.read_theme, "theme.yml", self.THEME.replace("features: [a]\n", ""), "features")):
            said = self.refused(reader, file, text)
            self.assertIn(file, said)
            self.assertIn(key, said)

    def test_a_key_that_is_unknown_stops_the_build_naming_file_and_key(self):
        # A typo such as `lable` would otherwise be a missing label here and a silently ignored key elsewhere.
        for reader, file, text, key in (
                (made.read_groups, "groups.yml", self.GROUPS.replace("title: X", "title: X, extra: 1"), "extra"),
                (made.read_ways_in, "ways-in.yml", self.WAYS_IN.replace("what: w", "what: w, extra: 1"), "extra"),
                (site.read_theme, "theme.yml", self.THEME + "extra: 1\n", "extra")):
            said = self.refused(reader, file, text)
            self.assertIn(file, said)
            self.assertIn(key, said)

    def test_a_value_of_the_wrong_type_stops_the_build_naming_file_and_key(self):
        for reader, file, text, key in (
                (made.read_groups, "groups.yml", self.GROUPS.replace("title: X", "title: [X]"), "title"),
                (made.read_groups, "groups.yml", self.GROUPS.replace("name: x", "name: no"), "name"),
                (made.read_ways_in, "ways-in.yml", self.WAYS_IN.replace("page: p.md", "page: 3"), "page"),
                (site.read_theme, "theme.yml", self.THEME.replace("features: [a]", "features: a"), "features")):
            said = self.refused(reader, file, text)
            self.assertIn(file, said)
            self.assertIn(key, said)


class RelinkedTest(unittest.TestCase):

    def test_a_relative_source_in_raw_html_inside_doc_stays_for_zensical_to_move(self):
        # Measured on the site: core/how-it-works/ asked ../../images/dummy.svg, as Zensical moved a source that had
        # been moved one level down already; a page served one directory lower is Zensical's to account for.
        text = '<img align="left" src="images/dummy.svg" alt="a dummy">\n![shown](images/b.svg)\n'

        for page in ("/r/doc/how-it-works.md", "/r/doc/index.md"):
            self.assertEqual(links.relinked(text, page, "/r/doc", "porelo", "0" * 40), text, page)

    def test_a_raw_html_source_that_leaves_doc_points_at_the_repository(self):
        text = '<img src="../build/a.svg">'

        self.assertEqual(links.relinked(text, "/r/doc/page.md", "/r/doc", "porelo", "0" * 40),
                         f'<img src="https://github.com/porelo-ai/porelo/blob/{"0" * 40}/build/a.svg">')

    def test_an_absolute_or_external_source_stays(self):
        text = '<img src="https://example.org/a.svg"> <img src="/a.svg"> <a href="#top">top</a>'

        self.assertEqual(links.relinked(text, "/r/doc/page.md", "/r/doc", "porelo", "0" * 40), text)


    def test_a_link_to_the_decisions_points_at_the_repository(self):
        commit = "0" * 40
        text = "[why](decisions.md#d12) [also](./decisions.md) [kept](faq.md)"

        self.assertEqual(links.relinked(text, "/r/doc/page.md", "/r/doc", "porelo", commit),
                         f"[why](https://github.com/porelo-ai/porelo/blob/{commit}/doc/decisions.md#d12) "
                         f"[also](https://github.com/porelo-ai/porelo/blob/{commit}/doc/decisions.md) [kept](faq.md)")

    def test_only_the_decisions_at_the_top_of_doc_are_left_out(self):
        text = "[a](sub/decisions.md)"

        self.assertEqual(links.relinked(text, "/r/doc/page.md", "/r/doc", "porelo", "0" * 40), text)


class FetchTest(unittest.TestCase):

    def test_takes_the_default_branch_even_when_a_release_is_tagged(self):
        # Decided: the site shows what is on main, so new pages appear within the hour of a push.
        with tempfile.TemporaryDirectory() as tmp:
            repository = os.path.join(tmp, "repository")
            subprocess.run(["git", "init", "-q", "-b", "main", repository], check=True)
            for message in ("released", "after the release"):
                subprocess.run(["git", "-C", repository, "-c", "user.name=t", "-c", "user.email=t@t", "-c",
                                "commit.gpgSign=false", "commit", "-q", "--allow-empty", "-m", message], check=True)
                if message == "released":
                    subprocess.run(["git", "-C", repository, "-c", "tag.gpgSign=false", "tag", "v0.4.0"], check=True)
            head = subprocess.run(["git", "-C", repository, "rev-parse", "HEAD"], check=True, capture_output=True,
                                  text=True).stdout.strip()

            taken = sources.fetch("repository", repository, os.path.join(tmp, "checkout"))

        self.assertEqual(taken["commit"], head)
        self.assertEqual(taken["ref"], "main")


class LeftOutTest(unittest.TestCase):

    def test_the_decisions_leave_the_nav_and_a_section_that_held_only_them(self):
        nav = ["index.md", {"Decisions": "decisions.md"}, {"More": ["faq.md", "decisions.md"]},
               {"Only": ["decisions.md"]}]

        self.assertEqual(navigation.without_left_out(nav), ["index.md", {"More": ["faq.md"]}])

    def test_a_section_without_a_nav_leaves_the_decisions_out(self):
        with tempfile.TemporaryDirectory() as checkout:
            os.makedirs(os.path.join(checkout, "doc"))
            for page in ("index.md", "decisions.md", "faq.md"):
                open(os.path.join(checkout, "doc", page), "w", encoding="utf-8").close()

            self.assertEqual(navigation.nav_of(checkout, "core"), ["core/index.md", "core/faq.md"])

    def test_the_site_holds_no_decisions_page(self):
        def readable(name, url, where):
            os.makedirs(os.path.join(where, "doc"))
            for page, text in (("index.md", f"# {name}\n\n[why](decisions.md)\n"), ("decisions.md", "# D\n")):
                with open(os.path.join(where, "doc", page), "w", encoding="utf-8") as file:
                    file.write(text)
            return {"name": name, "ref": "main", "commit": "0" * 40}

        parts = [("porelo-project", "https://github.com/porelo-ai/porelo-project.git", "")]
        with tempfile.TemporaryDirectory() as out, \
                mock.patch.object(site, "parts", return_value=parts), \
                mock.patch.object(site, "fetch", side_effect=readable):
            site.assemble(os.path.join(out, "site"), {"repositories": {}}, {}, fetched_files(out))
            docs = os.path.join(out, "site", "docs", "porelo-project")
            self.assertEqual(sorted(os.listdir(docs)), ["index.md"])
            with open(os.path.join(docs, "index.md"), encoding="utf-8") as file:
                self.assertIn("https://github.com/porelo-ai/porelo-project/blob/", file.read())


class AssembleTest(unittest.TestCase):

    def run_with(self, fetched):
        project = {"repositories": {}}
        parts = [("porelo-project", "https://github.com/porelo-ai/porelo-project.git", ""),
                 ("core", "https://github.com/porelo-ai/porelo.git", "")]
        with tempfile.TemporaryDirectory() as out, \
                mock.patch.object(site, "parts", return_value=parts), \
                mock.patch.object(site, "fetch", side_effect=fetched):
            return site.assemble(os.path.join(out, "site"), project, {}, fetched_files(out))

    def test_a_repository_that_cannot_be_read_fails_the_build(self):
        def unreadable(name, url, where):
            raise subprocess.CalledProcessError(128, ["git", "fetch"], stderr="remote: Duplicate header")

        with self.assertRaises(SystemExit) as stopped:
            self.run_with(unreadable)
        self.assertIn("porelo-project", str(stopped.exception.code))
        self.assertIn("core", str(stopped.exception.code))

    def test_one_repository_that_cannot_be_read_fails_it_too(self):
        def one_unreadable(name, url, where):
            if name == "core":
                raise subprocess.CalledProcessError(128, ["git", "fetch"], stderr="not found")
            os.makedirs(os.path.join(where, "doc"))
            with open(os.path.join(where, "doc", "index.md"), "w", encoding="utf-8") as page:
                page.write("# The project\n")
            return {"name": name, "ref": "main", "commit": "0" * 40}

        with self.assertRaises(SystemExit) as stopped:
            self.run_with(one_unreadable)
        self.assertIn("core", str(stopped.exception.code))
        self.assertNotIn("porelo-project", str(stopped.exception.code))

    def test_the_site_is_built_with_material_tabs_search_and_both_schemes(self):
        def readable(name, url, where):
            os.makedirs(os.path.join(where, "doc"))
            with open(os.path.join(where, "doc", "index.md"), "w", encoding="utf-8") as page:
                page.write(f"# {name}\n")
            return {"name": name, "ref": "main", "commit": "0" * 40}

        project = {"repositories": {}}
        parts = [("porelo-project", "https://github.com/porelo-ai/porelo-project.git", "")]
        with tempfile.TemporaryDirectory() as out, \
                mock.patch.object(site, "parts", return_value=parts), \
                mock.patch.object(site, "fetch", side_effect=readable):
            site.assemble(os.path.join(out, "site"), project, {}, fetched_files(out))
            with open(os.path.join(out, "site", "mkdocs.yml"), encoding="utf-8") as file:
                config = yaml.safe_load(file)

        theme = config["theme"]
        self.assertEqual(theme["name"], "material")
        self.assertIn("navigation.tabs", theme["features"])
        self.assertEqual([scheme["scheme"] for scheme in theme["palette"]], ["default", "slate"])
        self.assertTrue(all("prefers-color-scheme" in scheme["media"] for scheme in theme["palette"]))
        self.assertIn("search", config["plugins"])

    def test_the_home_page_offers_a_way_in_for_each_reader_whose_page_is_there(self):
        pages = {"core": ["index.md", "pitch.md", "how-it-works.md", "corporate-security.md"],
                 "porelo-project": ["index.md"]}

        def readable(name, url, where):
            os.makedirs(os.path.join(where, "doc"))
            for page in pages[name]:
                with open(os.path.join(where, "doc", page), "w", encoding="utf-8") as file:
                    file.write(f"# {page}\n")
            return {"name": name, "ref": "main", "commit": "0" * 40}

        parts = [("core", "https://github.com/porelo-ai/porelo.git", ""),
                 ("porelo-project", "https://github.com/porelo-ai/porelo-project.git", "")]

        def home():
            # A home page of the test's own: the site's text may change without breaking this test.
            with tempfile.TemporaryDirectory() as out:
                fixture = os.path.join(out, "home.md")
                with open(fixture, "w", encoding="utf-8") as file:
                    file.write(f"# What it is\n\n## Install\n\n{made.WAYS_MARKER}\n\n{made.PARTS_MARKER}\n")
                with mock.patch.object(site, "parts", return_value=parts), \
                        mock.patch.object(site, "fetch", side_effect=readable), \
                        mock.patch.object(made, "HOME", fixture):
                    site.assemble(os.path.join(out, "site"), {"repositories": {}}, {}, fetched_files(out))
                    with open(os.path.join(out, "site", "docs", "index.md"), encoding="utf-8") as file:
                        return file.read()

        text = home()
        self.assertIn("**If you have thirty seconds**", text)
        self.assertIn("[The elevator pitch](core/pitch.md)", text)
        self.assertIn("[How it works](core/how-it-works.md)", text)
        self.assertIn("[Porelo in a company](core/corporate-security.md)", text)
        self.assertNotIn("If you want to build it with us", text, "hidden while porelo-project has no contributing page")
        # The page's own text comes first, then the ways in at their marker, then the parts at theirs.
        self.assertLess(text.index("# What it is"), text.index("## Install"))
        self.assertLess(text.index("## Install"), text.index("If you have thirty seconds"))
        self.assertLess(text.index("If you have thirty seconds"), text.index("| Part | What it is |"))
        self.assertNotIn(made.WAYS_MARKER, text)
        self.assertNotIn(made.PARTS_MARKER, text)

        pages["porelo-project"].append("contributing.md")
        self.assertIn("[Contributing](porelo-project/contributing.md)", home(), "shown once the page is there")

    def test_the_sites_own_pages_are_built_served_and_linked_from_the_home_page(self):
        def readable(name, url, where):
            os.makedirs(os.path.join(where, "doc"))
            with open(os.path.join(where, "doc", "index.md"), "w", encoding="utf-8") as page:
                page.write(f"# {name}\n")
            return {"name": name, "ref": "main", "commit": "0" * 40}

        parts = [("porelo-project", "https://github.com/porelo-ai/porelo-project.git", "")]
        with tempfile.TemporaryDirectory() as out, \
                mock.patch.object(site, "parts", return_value=parts), \
                mock.patch.object(site, "fetch", side_effect=readable):
            site.assemble(os.path.join(out, "site"), {"repositories": {}}, {}, fetched_files(out))
            docs = os.path.join(out, "site", "docs")
            for page in ("github-app.md", "github-app-own.md"):
                self.assertTrue(os.path.isfile(os.path.join(docs, page)), page)
            self.assertFalse(os.path.exists(os.path.join(docs, "home.md")), "the home page is index.md")
            with open(os.path.join(docs, "index.md"), encoding="utf-8") as file:
                home = file.read()
            with open(os.path.join(out, "site", "mkdocs.yml"), encoding="utf-8") as file:
                config = yaml.safe_load(file)

        self.assertIn("](github-app.md)", home)
        self.assertLess(home.index("## Where to read on"), home.index("](github-app.md)"))
        self.assertLess(home.index("](github-app.md)"), home.index("## The parts"))
        self.assertNotIn(made.WAYS_MARKER, home)
        # Not a tab of their own, and not an "in the docs but not in nav" notice that a strict build could refuse.
        self.assertEqual([entry for entry in config["nav"] if isinstance(entry, str)], [])
        for page in ("github-app.md", "github-app-own.md"):
            self.assertIn(f"/{page}", config["not_in_nav"].split(), page)

    def test_every_repository_read_builds(self):
        def readable(name, url, where):
            os.makedirs(os.path.join(where, "doc"))
            with open(os.path.join(where, "doc", "index.md"), "w", encoding="utf-8") as page:
                page.write(f"# {name}\n")
            return {"name": name, "ref": "main", "commit": "0" * 40}

        self.assertEqual([part["name"] for part in self.run_with(readable)], ["porelo-project", "core"])

    def test_a_repository_whose_doc_holds_only_images_is_not_a_section(self):
        # Its README's maturity graphic lives in doc/images; as a section it would be a menu entry and a home page row
        # that lead nowhere.
        def readable(name, url, where):
            os.makedirs(os.path.join(where, "doc", "images"))
            if name == "core":
                with open(os.path.join(where, "doc", "index.md"), "w", encoding="utf-8") as page:
                    page.write(f"# {name}\n")
            with open(os.path.join(where, "doc", "images", "crazy-chicken.svg"), "w", encoding="utf-8") as image:
                image.write("<svg/>")
            return {"name": name, "ref": "main", "commit": "0" * 40}

        self.assertEqual([part["name"] for part in self.run_with(readable)], ["core"])


def texts(out, groups=None):
    """A text for every tab of the groups given (the module's, as a test patched them, by default), in a folder of the
    test's own."""
    where = os.path.join(out, "texts")
    os.makedirs(where)
    for tab, members in (made.GROUPS if groups is None else groups):
        with open(os.path.join(where, f"{made.slug(tab)}.md"), "w", encoding="utf-8") as file:
            file.write(f"# {tab}\n\nWhat it is.\n\n{made.MARKER}\n\n## Install\n")
    return where


class MenuTest(unittest.TestCase):

    # Groups of the test's own: a change to the site's real groups changes no outcome here. A case that needs other
    # groups patches them again inside.
    GROUPS = [("Porelo", [("core", "core", "Core")]),
              ("agents", [("claude", "claude", "Claude Code"), ("pi", "pi", "Pi")]),
              ("tools", [("x", "x", "X"), ("y", "y", "Y")])]

    def setUp(self):
        patcher = mock.patch.object(made, "GROUPS", self.GROUPS)
        patcher.start()
        self.addCleanup(patcher.stop)

    @staticmethod
    def config(names, first=None):
        def readable(name, url, where):
            os.makedirs(os.path.join(where, "doc"))
            page = (first or {}).get(name, "index.md")
            with open(os.path.join(where, "doc", page), "w", encoding="utf-8") as file:
                file.write(f"# {name}\n")
            return {"name": name, "ref": "main", "commit": "0" * 40}

        parts = [(name, f"https://github.com/porelo-ai/{name}.git", f"what {name} is") for name in names]
        with tempfile.TemporaryDirectory() as out, \
                mock.patch.object(site, "parts", return_value=parts), \
                mock.patch.object(site, "fetch", side_effect=readable), \
                mock.patch.object(made, "OVERVIEWS", texts(out)):
            site.assemble(os.path.join(out, "site"), {"repositories": {}}, {}, fetched_files(out))
            with open(os.path.join(out, "site", "mkdocs.yml"), encoding="utf-8") as file:
                config = yaml.safe_load(file)
            docs = os.path.join(out, "site", "docs")
            written = os.path.isfile(os.path.join(docs, "index.md"))
            overviews = {}
            if os.path.isdir(os.path.join(docs, "groups")):
                for tab in os.listdir(os.path.join(docs, "groups")):
                    with open(os.path.join(docs, "groups", tab, "index.md"), encoding="utf-8") as file:
                        overviews[tab] = file.read()
        return config, written, overviews

    def test_the_menu_is_a_tab_per_kind_of_part_with_each_repository_a_section(self):
        # Groups of the test's own: a repository added to the site's groups breaks nothing here. The tab porelo opens
        # on its one part's pages; a tab with several parts on its overview; one with a single part taken, on that part.
        groups = [("Porelo", [("a", "a", "A")]),
                  ("pair", [("b", "b label", "B"), ("c", "c", "C")]),
                  ("half", [("d", "d", "D"), ("e", "e", "E")]),
                  ("none", [("f", "f", "F")])]
        with mock.patch.object(made, "GROUPS", groups):
            config, _, _ = self.config(["c", "a", "d", "b"])

        self.assertEqual(config["nav"][1:], [
            {"Porelo": ["a/index.md"]},
            {"pair": ["groups/pair/index.md", {"b label": ["b/index.md"]}, {"c": ["c/index.md"]}]},
            {"half": [{"d": ["d/index.md"]}]},
        ])

    def test_a_tab_of_several_repositories_opens_on_its_text_with_a_line_per_repository(self):
        # Without it the tab opened on the first repository's first page, with no word of what the group is.
        _, _, overviews = self.config(["claude", "pi"], first={"pi": "about.md"})

        self.assertEqual(sorted(overviews), ["agents"])
        self.assertEqual(overviews["agents"], "# agents\n\nWhat it is.\n\n"
                         "- [Claude Code](../../claude/index.md) - what claude is\n"
                         "- [Pi](../../pi/about.md) - what pi is\n\n## Install\n")

    def test_a_tab_with_an_address_of_its_own_keeps_it_whatever_the_tab_is_called(self):
        # Renaming a tab would otherwise move its overview, and every link to it from outside would be dead.
        with mock.patch.object(made, "PAGES", {"tools": "kept"}):
            config, _, overviews = self.config(["x", "y"])

        self.assertEqual(config["nav"][1:], [
            {"tools": ["groups/kept/index.md", {"x": ["x/index.md"]}, {"y": ["y/index.md"]}]}])
        self.assertEqual(sorted(overviews), ["kept"])

    def test_the_home_page_lists_a_part_under_its_menu_name(self):
        parts = [{"name": name, "first": f"{name}/index.md", "description": "what", "ref": "main", "commit": "0" * 40}
                 for name in ("claude", "new-mcp")]
        with tempfile.TemporaryDirectory() as out:
            home = os.path.join(out, "home.md")
            with open(home, "w", encoding="utf-8") as file:
                file.write(f"{made.WAYS_MARKER}\n\n{made.PARTS_MARKER}\n")
            text = made.landing(parts, out, home)

        self.assertIn("| [claude](claude/index.md) | what |", text)
        self.assertIn("| [New MCP](new-mcp/index.md) | what |", text)

    def test_a_tab_of_several_repositories_without_its_text_fails_the_build(self):
        # Published as it was, the tab would open on a page with nothing to say what the group is.
        with tempfile.TemporaryDirectory() as empty, \
                mock.patch.object(made, "GROUPS", [("pair", [("a", "a", "A"), ("b", "b", "B")])]):
            with self.assertRaises(SystemExit):
                made.grouped({"a": ["a/index.md"], "b": ["b/index.md"]}, {}, empty)

    def test_a_text_without_the_place_for_its_repositories_fails_the_build(self):
        # The list of repositories would be left out without a word.
        with tempfile.TemporaryDirectory() as where, \
                mock.patch.object(made, "GROUPS", [("pair", [("a", "a", "A"), ("b", "b", "B")])]):
            with open(os.path.join(where, "pair.md"), "w", encoding="utf-8") as file:
                file.write("# Pair\n")
            with self.assertRaises(SystemExit):
                made.grouped({"a": ["a/index.md"], "b": ["b/index.md"]}, {}, where)

    def test_an_overview_links_an_external_first_page_as_it_is_and_folds_a_description(self):
        with tempfile.TemporaryDirectory() as where, \
                mock.patch.object(made, "GROUPS", [("a pair", [("a", "a", "A"), ("b", "b", "B")])]):
            with open(os.path.join(where, "a-pair.md"), "w", encoding="utf-8") as file:
                file.write(f"# Pair\n\n{made.MARKER}\n")
            _, pages = made.grouped({"a": ["https://example.org/a"], "b": ["b/my page.md"]},
                                        {"a": "line one\nline two"}, where)

        self.assertIn("- [A](https://example.org/a) - line one line two", pages["groups/a-pair/index.md"])
        self.assertIn("- [B](../../b/my%20page.md)", pages["groups/a-pair/index.md"])

    def test_a_repository_no_group_names_is_a_tab_of_its_own_at_the_end(self):
        config, _, _ = self.config(["newcomer", "core"])

        self.assertEqual(config["nav"][1:], [{"Porelo": ["core/index.md"]}, {"Newcomer": ["newcomer/index.md"]}])

    def test_a_group_with_nothing_built_is_left_out(self):
        config, _, _ = self.config(["core", "pi"])

        self.assertEqual([next(iter(tab)) for tab in config["nav"][1:]], ["Porelo", "agents"])

    def test_the_first_tab_holds_the_ways_through_the_site(self):
        menu, named = made.start_tab()
        (tab, entries), = menu.items()
        self.assertEqual(tab, "Start here")
        self.assertEqual(entries[0], "start/index.md")
        self.assertEqual(len(entries), len(named))

    def test_a_page_the_first_tab_does_not_name_stops_the_build(self):
        with tempfile.TemporaryDirectory() as where:
            for name in ("index.md", "computer.md", "host.md", "cloud.md", "forgotten.md"):
                with open(os.path.join(where, name), "w", encoding="utf-8") as page:
                    page.write("# A page\n")
            with self.assertRaisesRegex(SystemExit, "forgotten.md"):
                made.start_tab(where=where)

    def test_the_landing_page_is_written_and_has_no_tab(self):
        config, written, _ = self.config(["core"])

        self.assertTrue(written)
        self.assertNotIn("index.md", str(config["nav"][1:]).replace("core/index.md", ""))
        self.assertEqual(config["not_in_nav"].split(), ["/index.md", "/github-app-own.md", "/github-app.md"])


class GitStallTest(unittest.TestCase):

    def test_a_host_that_never_answers_ends_the_call(self):
        with socket.create_server(("127.0.0.1", 0)) as silent, \
                mock.patch.object(sources, "STALL_SECONDS", 2):
            address = f"http://127.0.0.1:{silent.getsockname()[1]}/x.git"
            # A process of its own, so a git that hangs fails the test rather than holding it.
            hung = subprocess.run(["git", "ls-remote", address], env=sources.git_env(), capture_output=True,
                                  timeout=20)
        self.assertNotEqual(0, hung.returncode)
        self.assertIn(b"too slow", hung.stderr.lower())


if __name__ == "__main__":
    unittest.main()
