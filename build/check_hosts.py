"""No page and no style sheet of the built site makes the reader's browser load something from another host.

Run as `python build/check_hosts.py <site directory>` after the site is built. A link a reader follows is none of it.
What a script asks for by itself is not seen here, but for the two places known in the theme's: a diagram, which
check_diagrams.py holds, and the element for which it asks a forge for a repository's figures.
"""

import html.parser
import os
import re
import sys
import urllib.parse

from sources import SITE_URL

OWN = urllib.parse.urlsplit(SITE_URL).netloc

# Any address counts as loaded but in these places, so a form nobody thought of stops the build, not the other way
# round: a link a person follows or a search engine reads, and words.
FOLLOWED = {("a", "href"), ("a", "xlink:href"), ("area", "href")}
WORDS = {"action", "alt", "cite", "class", "content", "formaction", "id", "label", "name", "ping", "placeholder",
         "summary", "title", "value"}
READ = {"alternate", "author", "canonical", "help", "license", "me", "next", "nofollow", "noopener", "noreferrer",
        "prev", "search"}
SETS = {"srcset", "imagesrcset"}

# The strings and addresses of a style sheet, each read whole, so one inside another is none of its own.
IN_STYLE = re.compile(r"""url\(\s*([^"'\s)][^)]*)\)|"([^"]*)"|'([^']*)'""", re.IGNORECASE)
COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
ESCAPE = re.compile(r"\\(?:([0-9a-fA-F]{1,6})\s?|(.))")
ADDRESS = re.compile(r"(?:(?:https?|wss?|ftp):/*|//+)([^/?#]*)", re.IGNORECASE)


def foreign(address):
    """Whether a browser would go to another host for it; it takes a backslash for a slash and drops line breaks."""
    host = ADDRESS.match(re.sub(r"[\t\r\n]", "", address).strip().replace("\\", "/"))
    return bool(host) and host.group(1).lower().removesuffix(":443") != OWN


def in_style(text):
    def plain(escape):
        code = int(escape.group(1), 16) if escape.group(1) else None
        return escape.group(2) if code is None else chr(code) if code < 0x110000 else ""

    strings = (first or second or third for first, second, third in
               IN_STYLE.findall(ESCAPE.sub(plain, COMMENT.sub(" ", text))))
    return [string for string in strings if foreign(string)]


class Loads(html.parser.HTMLParser):
    """What a page or a picture loads from another host."""

    def __init__(self):
        super().__init__()
        self.found = []
        self.style = False

    def handle_starttag(self, tag, attrs):
        attrs = {name: value or "" for name, value in attrs}
        self.style = tag == "style"
        read = tag == "link" and set(attrs.get("rel", "").lower().split()) <= READ
        for name, value in attrs.items():
            if name == "style" or "url(" in value.lower():
                self.found += in_style(value)
            elif name == "srcdoc":
                inside = Loads()
                inside.feed(value)
                self.found += inside.found
            elif name in SETS:
                self.found += [part for part in re.split(r"[\s,]+", value) if foreign(part)]
            elif name == "content" and attrs.get("http-equiv", "").lower() == "refresh":
                self.found += [part for part in re.split(r"[\s;='\"]+", value) if foreign(part)]
            elif name in WORDS or (tag, name) in FOLLOWED or (read and name == "href"):
                continue
            elif name.startswith(("data-", "aria-")) or (":" in name and name != "xlink:href") or name == "xmlns":
                continue
            elif foreign(value):
                self.found.append(value)
        if attrs.get("data-md-component") == "source":
            self.found.append("a repository's figures from its forge")

    def handle_endtag(self, tag):
        self.style = False

    def handle_data(self, data):
        if self.style:
            self.found += in_style(data)

    def handle_pi(self, data):
        if data.lower().startswith("xml-stylesheet"):
            self.found += in_style(data)


def text_of(path):
    """A file's text; an address is ASCII, so one in an unknown encoding is still seen."""
    with open(path, "rb") as opened:
        held = opened.read()
    if held.startswith((b"\xff\xfe", b"\xfe\xff")):
        return held.decode("utf-16", errors="replace")
    try:
        return held.decode("utf-8-sig")
    except UnicodeDecodeError:
        return held.decode("latin-1")


def faults(site):
    """Each (file, what it loads) from another host, and how many pages and style sheets were read."""
    found, read = [], 0
    for root, _, files in os.walk(site):
        for file in sorted(files):
            if not file.lower().endswith((".html", ".css", ".svg")):
                continue
            path = os.path.join(root, file)
            text = text_of(path)
            read += 1
            if file.lower().endswith(".css"):
                loads = in_style(text)
            else:
                page = Loads()
                page.feed(text)
                loads = page.found
            found += [(os.path.relpath(path, site), load) for load in loads]
    return found, read


def main():
    if len(sys.argv) != 2 or not os.path.isfile(os.path.join(sys.argv[1], "index.html")):
        raise SystemExit("usage: python build/check_hosts.py <built site directory>")
    found, read = faults(sys.argv[1])
    for file, load in found:
        print(f"FAULT {file} loads {load}")
    if found:
        raise SystemExit(f"{len(found)} loads from another host")
    print(f"OK    none of {read} pages, pictures and style sheets loads anything from another host")


if __name__ == "__main__":
    main()
