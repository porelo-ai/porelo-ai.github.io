"""Tests for build/check_hosts.py: what a page loads from another host tells that host who reads the page."""

import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "build"))
import check_hosts  # noqa: E402
from test_check_images import write  # noqa: E402


def loads(path, text):
    """What the check says one file of a site loads from another host."""
    with tempfile.TemporaryDirectory() as site:
        write(site, path, text)
        found, read = check_hosts.faults(site)
    assert read == 1, read
    return [load for _, load in found]


class FaultsTest(unittest.TestCase):

    def test_everything_a_page_loads_from_another_host_is_found(self):
        for text, load in (
                ('<link rel="stylesheet" href="https://fonts.example.org/css">', "https://fonts.example.org/css"),
                ('<link rel="preconnect" href="https://fonts.example.org" crossorigin>', "https://fonts.example.org"),
                ('<script src="//cdn.example.org/a.js"></script>', "//cdn.example.org/a.js"),
                ('<img src="HTTPS://img.example.org/a.png">', "HTTPS://img.example.org/a.png"),
                ('<img srcset="a.png 1x, https://img.example.org/b.png 2x">', "https://img.example.org/b.png"),
                ('<iframe src="https://video.example.org/1"></iframe>', "https://video.example.org/1"),
                ('<svg><image href="https://img.example.org/a.png"/></svg>', "https://img.example.org/a.png"),
                ('<p style="background: url(https://img.example.org/a.png)">x</p>', "https://img.example.org/a.png"),
                ('<style>@import "https://fonts.example.org/css";</style>', "https://fonts.example.org/css"),
                ('<link rel="alternate stylesheet" href="https://a.example.org/a">', "https://a.example.org/a"),
                ('<link rel="preload" imagesrcset="https://a.example.org/a 1x">', "https://a.example.org/a"),
                ('<base href="https://a.example.org/">', "https://a.example.org/"),
                ('<meta http-equiv="Refresh" content="0;url=https://a.example.org/">', "https://a.example.org/"),
                ('<iframe srcdoc="&lt;img src=https://a.example.org/a&gt;"></iframe>', "https://a.example.org/a"),
                ('<video poster="https://a.example.org/a"></video>', "https://a.example.org/a"),
                ('<object data="https://a.example.org/a"></object>', "https://a.example.org/a"),
                ('<svg><feImage xlink:href="https://a.example.org/a"/></svg>', "https://a.example.org/a"),
                ('<svg><path fill="url(https://a.example.org/a#x)"/></svg>', "https://a.example.org/a#x"),
                ('<a href="https://github.com/x" data-md-component="source">x</a>',
                 "a repository's figures from its forge")):
            self.assertEqual(loads("a/index.html", text), [load], text)

    def test_a_style_sheet_that_loads_from_another_host_is_found(self):
        self.assertEqual(loads("a.css", "@font-face { src: url('https://fonts.example.org/a.woff2') }"),
                         ["https://fonts.example.org/a.woff2"])

        for text in ('@import"https://a.example.org/a";', "a{background:image-set('https://a.example.org/a' 1x)}",
                     r"a{background:url(\68ttps://a.example.org/a)}", "@import/**/'https://a.example.org/a';"):
            self.assertEqual(loads("a.css", text), ["https://a.example.org/a"], text)

    def test_every_spelling_a_browser_takes_for_another_host_is_foreign(self):
        for address in (r"\\a.example.org\a", r"/\a.example.org/a", "///a.example.org/a", "https:///a.example.org/a",
                        "http:a.example.org/a", " https://a.example.org", "ht\ntps://a.example.org/a",
                        f"https://{check_hosts.OWN}.example.org/a", f"https://{check_hosts.OWN}@a.example.org/a"):
            self.assertTrue(check_hosts.foreign(address), address)
        for address in ("a/b.png", "/a//b.png", "#a", "data:text/plain,https://a.example.org", "",
                        f"https://{check_hosts.OWN.upper()}:443/a.png"):
            self.assertFalse(check_hosts.foreign(address), address)

    def test_a_picture_is_read_whatever_its_ending_or_encoding(self):
        picture = '<?xml-stylesheet href="https://a.example.org/a"?><svg><title>\u00fc</title></svg>'
        for name, encoding in (("a.SVG", "utf-8"), ("a.svg", "latin-1"), ("a.svg", "utf-16")):
            with tempfile.TemporaryDirectory() as site:
                with open(os.path.join(site, name), "wb") as file:
                    file.write(picture.encode(encoding))
                self.assertEqual(check_hosts.faults(site), ([(name, "https://a.example.org/a")], 1), encoding)

    def test_the_check_stops_the_build_on_a_fault_and_only_then(self):
        with tempfile.TemporaryDirectory() as site, mock.patch.object(sys, "argv", ["check_hosts.py", site]):
            write(site, "index.html", '<a href="https://github.com/porelo-ai">GitHub</a>')
            check_hosts.main()
            write(site, "a/index.html", '<img src="https://a.example.org/a.png">')
            with self.assertRaisesRegex(SystemExit, "1 loads from another host"):
                check_hosts.main()

    def test_a_link_a_reader_follows_and_the_sites_own_files_are_none(self):
        for text in ('<a href="https://github.com/porelo-ai">GitHub</a>',
                     '<link rel="canonical" href="https://porelo.example.org/a/">',
                     '<link rel="me" href="https://b.example.org">',
                     '<img alt="https://a.example.org" src="a.png">', '<svg xmlns="http://www.w3.org/2000/svg"></svg>',
                     '<script src="/mermaid/mermaid.min.js"></script><img src="../a.png">',
                     f'<img src="{check_hosts.SITE_URL}a.png">',
                     '<img src="data:image/svg+xml;utf8,<svg xmlns=\'http://www.w3.org/2000/svg\'/>">',
                     "<code>url(https://img.example.org/a.png)</code>"):
            self.assertEqual(loads("a/index.html", text), [], text)
        self.assertEqual(loads("a.css", "a { background: url(files/a.png) }"), [])


if __name__ == "__main__":
    unittest.main()
