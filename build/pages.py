"""The pages the site makes itself: the menu and each tab's overview, the home page with its ways in and parts, and
the site's own pages. The tables behind them are YAML files beside this module, checked when read."""

import os
import re
import urllib.parse


from nav import first_page
from sources import log, read_table

BUILD = os.path.dirname(os.path.abspath(__file__))

GROUPS_FILE = os.path.join(BUILD, "groups.yml")
WAYS_IN_FILE = os.path.join(BUILD, "ways-in.yml")

START_FILE = os.path.join(BUILD, "start.yml")
START_SHAPE = {"tab": str, "pages": [{"page": str, "label": str}]}

GROUPS_SHAPE = [{"tab": str, "page?": str, "members": [{"name": str, "label": str, "title": str}]}]
WAYS_IN_SHAPE = [{"heading": str, "title": str, "page": str, "what": str}]


def read_groups(path=GROUPS_FILE):
    """Each tab and its members as (tab, [(name, menu label, title)])."""
    return [(group["tab"], [(m["name"], m["label"], m["title"]) for m in group["members"]])
            for group in read_table(path, GROUPS_SHAPE)]


def read_pages(path=GROUPS_FILE):
    """The address of the overview of each tab that names one, by tab."""
    return {group["tab"]: group["page"] for group in read_table(path, GROUPS_SHAPE) if "page" in group}


def read_ways_in(path=WAYS_IN_FILE):
    """Each way in as (heading, title, page, what)."""
    return [(w["heading"], w["title"], w["page"], w["what"]) for w in read_table(path, WAYS_IN_SHAPE)]


GROUPS = read_groups()
PAGES = read_pages()

# Here, so the texts are read and changed as pages; each is written as the page groups/<tab>/index.md of the site.
OVERVIEWS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "doc", "groups")

MARKER = "<!-- the repositories -->"


def slug(tab):
    """The tab's name in the address of its overview and in its text's file name."""
    return PAGES.get(tab, tab.lower().replace(" ", "-"))


# Words of a repository's name the menu writes in capitals throughout.
CAPITALS = {"mcp"}


def menu_name(name):
    """A repository's name in the menu: its label, or for one no group names its own name's words, each capitalized."""
    for _, members in GROUPS:
        for member, label, _ in members:
            if member == name:
                return label
    return " ".join(word.upper() if word in CAPITALS else word.capitalize() for word in name.split("-"))


def grouped(sections, described, overviews=None):
    """The menu from each built repository's section, by name, grouped as GROUPS says, and each tab's overview.

    Returns the menu and the overview pages, each a path under docs/ with its text; described maps a repository's
    name to its description.
    """
    nav, named, pages = [], set(), {}
    for tab, members in GROUPS:
        named.update(name for name, _, _ in members)
        built = [(name, label, title) for name, label, title in members if name in sections]
        if not built:
            continue
        if tab == "Porelo":
            nav.append({tab: sections[built[0][0]]})
            continue
        entries = [{label: sections[name]} for name, label, _ in built]
        if len(built) > 1:
            # Named index.md, so the theme's navigation.indexes makes it the tab's own page.
            page = f"groups/{slug(tab)}/index.md"
            source = os.path.join(overviews or OVERVIEWS, f"{slug(tab)}.md")
            pages[page] = overview(source, page, built, sections, described)
            entries.insert(0, page)
        nav.append({tab: entries})
    for name, section in sections.items():
        if name not in named:
            log(f"{name} is in no group of the menu: a tab of its own")
            nav.append({menu_name(name): section})
    return nav, pages


def overview(source, page, built, sections, described):
    if not os.path.isfile(source):
        raise SystemExit(f"the tab's overview {page} has no text: {os.path.relpath(source)} is missing")
    with open(source, encoding="utf-8") as read:
        text = read.read()
    if text.count(MARKER) != 1:
        raise SystemExit(f"{os.path.relpath(source)} must hold the line {MARKER} once, where its repositories go")
    lines = []
    for name, _, title in built:
        first = first_page(sections[name])
        if first is None:
            raise SystemExit(f"cannot write the tab's overview {page}: {name}'s section names no page")
        link = first if re.match(r"^[a-z]+://", first) else urllib.parse.quote(
            os.path.relpath(first, os.path.dirname(page)))
        # A folded description from project.yml would end the list item at its first line break.
        what = " ".join(described.get(name, "").split())
        lines.append(f"- [{title}]({link})" + (f" - {what}" if what else ""))
    return text.replace(MARKER, "\n".join(lines))


# The site's own pages: every Markdown file directly under doc/ but the home page, served at the root under its own
# name and in no tab. A further page is one more file there.
SITE_DOC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "doc")


def site_pages(doc=None):
    """The file names of the site's own pages, the home page apart, in order."""
    where = doc or SITE_DOC
    return sorted(name for name in os.listdir(where)
                  if name.endswith(".md") and name != "home.md" and os.path.isfile(os.path.join(where, name)))


# The pages of the first tab, each with its text in doc/start/.
START = os.path.join(SITE_DOC, "start")


def start_tab(path=START_FILE, where=None):
    """The first tab as its menu entry and its pages' file names; every page named is there, and none is unnamed."""
    table = read_table(path, START_SHAPE)
    named = [entry["page"] for entry in table["pages"]]
    there = [name for name in os.listdir(where or START) if name.endswith(".md")]
    if sorted(named) != sorted(there):
        raise SystemExit(f"{os.path.relpath(path)} names {', '.join(sorted(named))}, "
                         f"but doc/start/ holds {', '.join(sorted(there))}")
    return {table["tab"]: [f"start/{entry['page']}" if entry["page"] == "index.md"
                           else {entry["label"]: f"start/{entry['page']}"} for entry in table["pages"]]}, named


WAYS_IN = read_ways_in()


def ways_in(docs):
    lines = []
    for heading, title, page, what in WAYS_IN:
        if os.path.isfile(os.path.join(docs, page)):
            # Two spaces: a line break, so the link stands under its heading rather than beside it.
            lines += [f"**{heading}**  ", f"[{title}]({page}) - {what}", ""]
    return lines


# The home page's text, read and changed as a page: what Porelo is, how to install it, then the collector's ways in and
# the parts at their markers.
HOME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "doc", "home.md")

WAYS_MARKER = "<!-- ways in -->"
PARTS_MARKER = "<!-- the parts -->"


def landing(built, docs, home=None):
    source = home or HOME
    with open(source, encoding="utf-8") as read:
        text = read.read()
    for marker in (WAYS_MARKER, PARTS_MARKER):
        if text.count(marker) != 1:
            raise SystemExit(f"{os.path.relpath(source)} must hold the line {marker} once")
    lines = ["| Part | What it is | Taken from |", "|---|---|---|"]
    for part in built:
        source_ref = f"`{part['ref']}` at `{part['commit'][:12]}`"
        lines.append(f"| [{menu_name(part['name'])}]({part['first']}) | {part['description']} | {source_ref} |")
    text = text.replace(WAYS_MARKER, "\n".join(ways_in(docs)).rstrip("\n"))
    return text.replace(PARTS_MARKER, "\n".join(lines))
