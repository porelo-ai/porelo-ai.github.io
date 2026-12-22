"""Tests for build/check_diagrams.py and for the script site.py gives a page with a diagram: without it the theme loads
Mermaid from a third party, which then learns who reads the page."""

import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "build"))
import check_diagrams  # noqa: E402
from test_assemble import site as collector  # noqa: E402
from test_check_images import write  # noqa: E402

DIAGRAM = '<pre class="mermaid"><code>flowchart</code></pre>'
OWN = f'<script src="{check_diagrams.SCRIPT}"></script>'


def built(pages, held=("mermaid/mermaid.min.js", "mermaid/LICENSE.txt")):
    """What the check says of a site with these pages."""
    with tempfile.TemporaryDirectory() as site:
        for path in held:
            write(site, path)
        for path, text in pages.items():
            write(site, path, text)
        return check_diagrams.faults(site)


class FaultsTest(unittest.TestCase):

    def test_a_diagram_drawn_by_the_sites_own_script_passes(self):
        self.assertEqual(built({"a/index.html": DIAGRAM + OWN, "b/index.html": "<p>none</p>"}), ([], 1))

    def test_a_diagram_without_the_sites_own_script_is_found(self):
        self.assertEqual(built({"a/index.html": DIAGRAM}),
                         ([f"a/index.html has a diagram and does not load {check_diagrams.SCRIPT}"], 1))

    def test_a_page_that_loads_the_script_from_the_third_party_too_is_found(self):
        foreign = '<script src="https://unpkg.com/mermaid@12/dist/mermaid.min.js"></script>'
        self.assertEqual(built({"a/index.html": DIAGRAM + OWN + foreign}),
                         (["a/index.html has a diagram and names unpkg.com"], 1))

    def test_a_block_shown_as_text_is_found(self):
        self.assertEqual(built({"a/index.html": "<pre><code>flowchart</code></pre>" + OWN})[0],
                         [f"a/index.html loads {check_diagrams.SCRIPT} and has no diagram: its block is shown as text"])

    def test_a_script_or_a_license_the_site_does_not_hold_is_found(self):
        self.assertEqual(built({"a/index.html": DIAGRAM + OWN}, held=()),
                         (["the site does not hold /mermaid/mermaid.min.js",
                           "the site does not hold /mermaid/LICENSE.txt"], 1))


class CollectorTest(unittest.TestCase):

    def assembled(self, text, mermaid=True):
        """The page x.md of a repository as the collector writes it, and the files it put beside it."""
        def readable(name, url, where):
            write(where, "doc/index.md", "# Core\n")
            write(where, "doc/x.md", text)
            return {"name": name, "ref": "main", "commit": "0" * 40}

        parts = [("core", "https://github.com/porelo-ai/porelo.git", "")]
        with tempfile.TemporaryDirectory() as out, mock.patch.object(collector, "parts", return_value=parts), \
                mock.patch.object(collector, "fetch", side_effect=readable):
            write(out, "tool/mermaid.min.js", "script")
            write(out, "tool/LICENSE", "license")
            collector.assemble(os.path.join(out, "site"), {"repositories": {}}, {},
                               os.path.join(out, "tool") if mermaid else None)
            docs = os.path.join(out, "site", "docs")
            with open(os.path.join(docs, "core", "x.md"), encoding="utf-8") as file:
                page = file.read()
            return page, sorted(os.listdir(os.path.join(docs, "mermaid"))) if mermaid else []

    def test_only_a_page_with_a_diagram_loads_the_script(self):
        page, held = self.assembled("# X\n\n```mermaid\nflowchart\n```\n")
        self.assertTrue(page.endswith(OWN + "\n"), page)
        self.assertEqual(held, ["LICENSE.txt", "mermaid.min.js"])
        self.assertNotIn("<script", self.assembled("# X\n\nMermaid is named.\n\n```sh\nls\n```\n")[0])

    def test_a_block_is_known_in_every_form_and_an_example_of_one_is_none(self):
        for text in ("> ```mermaid\n> flowchart\n> ```\n", "- ```mermaid\n  flowchart\n  ```\n",
                     "``` {.mermaid}\nflowchart\n```\n", "~~~mermaid\nflowchart\n~~~\n",
                     "```sh\nls\n```\n\n```mermaid\nflowchart\n```\n"):
            self.assertTrue(collector.has_diagram(text), text)
        for text in ("````md\n```mermaid\nflowchart\n```\n````\n", "```mermaidish\n```\n"):
            self.assertFalse(collector.has_diagram(text), text)

    def test_a_diagram_without_the_script_stops_the_build(self):
        with self.assertRaisesRegex(SystemExit, "core/x.md has a diagram.*--mermaid"):
            self.assembled("```mermaid\nflowchart\n```\n", mermaid=False)
        self.assertEqual(self.assembled("# X\n", mermaid=False)[0], "# X\n")


if __name__ == "__main__":
    unittest.main()
