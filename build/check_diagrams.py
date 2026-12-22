"""Every page with a diagram loads the script that draws it from the site itself.

Run as `python build/check_diagrams.py <site directory>` after the site is built. The theme loads Mermaid from
unpkg.com into the reader's browser unless a page has loaded it before, so a page that misses the site's own script
would tell a third party who reads it.
"""

import html.parser
import os
import sys

SCRIPT = "/mermaid/mermaid.min.js"
FOREIGN = "unpkg.com"


class Diagrams(html.parser.HTMLParser):
    """Whether a page has a diagram, and the src of every script it loads."""

    def __init__(self):
        super().__init__()
        self.drawn = False
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "mermaid" in (attrs.get("class") or "").split():
            self.drawn = True
        if tag == "script" and attrs.get("src"):
            self.scripts.append(attrs["src"])


def faults(site):
    """What is wrong, a line each, and how many pages have a diagram."""
    found, drawn = [], 0
    for root, _, files in os.walk(site):
        for file in sorted(files):
            if not file.endswith(".html"):
                continue
            path = os.path.join(root, file)
            page = os.path.relpath(path, site)
            with open(path, encoding="utf-8") as read:
                text = read.read()
            diagrams = Diagrams()
            diagrams.feed(text)
            if not diagrams.drawn:
                if SCRIPT in diagrams.scripts:
                    found.append(f"{page} loads {SCRIPT} and has no diagram: its block is shown as text")
                continue
            drawn += 1
            if SCRIPT not in diagrams.scripts:
                found.append(f"{page} has a diagram and does not load {SCRIPT}")
            if FOREIGN in text:
                found.append(f"{page} has a diagram and names {FOREIGN}")
    if drawn:
        for needed in (SCRIPT, "/mermaid/LICENSE.txt"):
            if not os.path.isfile(os.path.join(site, needed.lstrip("/"))):
                found.append(f"the site does not hold {needed}")
    return found, drawn


def main():
    if len(sys.argv) != 2 or not os.path.isfile(os.path.join(sys.argv[1], "index.html")):
        raise SystemExit("usage: python build/check_diagrams.py <built site directory>")
    found, drawn = faults(sys.argv[1])
    for fault in found:
        print(f"FAULT {fault}")
    if found:
        raise SystemExit(f"{len(found)} faults with the diagrams of {drawn} pages")
    print(f"OK    {drawn} pages have a diagram, each drawn by the site's own script")


if __name__ == "__main__":
    main()
