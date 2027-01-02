#!/usr/bin/env python3
"""Assembles one documentation site from the doc/ of every Porelo repository.

The list of repositories, and their order, is porelo-project's project.yml (sources.py); for each, the documentation
on its default branch is taken, so a page appears within the hour of a push, and the start page says at which commit.
A repository with no doc/ is left out and named in the log.

A section's order is the `nav` of that repository's own mkdocs.yml, when it has one; otherwise its index.md, then
its other pages by name (nav.py). A relative link that leaves doc/ (to the README, to a source file) would be dead on
the site, so it is turned into a link to that file in the repository, at the commit the section was built from
(links.py). The menu, the overviews and the home page are made by pages.py from the YAML tables beside it.

Reads only. A repository that cannot be read fails the build, naming it.

    site.py --out WORK [--project-yml FILE] [--local NAME=PATH ...] --fetched DIRECTORY
"""

import argparse
import json
import os
import re
import shutil
import subprocess

import yaml

from links import left_out, relinked
from nav import first_page, nav_of
from pages import BUILD, SITE_DOC, START, grouped, landing, site_pages, start_tab
from sources import ORG, SITE_URL, fetch, git, log, parts, project_yml, read_table, unread_stops

THEME_FILE = os.path.join(BUILD, "theme.yml")

THEME_SHAPE = {"name": str, "features": [str],
               "palette": [{"media": str, "scheme": str, "toggle": {"icon": str, "name": str}}]}


def read_theme(path=THEME_FILE):
    return read_table(path, THEME_SHAPE)


THEME = read_theme()

# The theme names its fonts at Google and asks GitHub for figures, each in the reader's browser: the fonts are the
# site's own files, and a template here stands in for the theme's.
OWN_THEME = {**THEME, "font": False, "custom_dir": os.path.join(BUILD, "theme")}
FONTS = os.path.join(BUILD, "fonts.css")
STYLES = [*(f"fonts/{font}/{style}.css" for font in ("inter", "jetbrains-mono") for style in ("wght", "wght-italic")),
          "fonts/fonts.css"]

# A Mermaid block becomes the element the theme draws a diagram in; every other fence stays code.
DIAGRAMS = {"pymdownx.superfences": {"custom_fences": [{"name": "mermaid", "class": "mermaid"}]}}
# A fence's opening or closing line, in a quote or a list too: its marks and what follows them.
FENCE = re.compile(r"^[\s>]*(?:(?:[-*+]|\d+[.)])\s+)*(`{3,}|~{3,})\s*([^`]*)$")

# The theme loads Mermaid from a third party unless the page has loaded it before, so a page with a diagram loads the
# site's own copy; it is large, so no other page does.
MERMAID = "\n\n<script src=\"/mermaid/mermaid.min.js\"></script>\n"

# What a page shows besides its text. Anything else in doc/ - a walk's JSON, a fixture - is not for the site.
ASSETS = (".png", ".svg", ".jpg", ".jpeg", ".gif", ".webp")

# The maturity graphic the home page shows, kept here rather than taken from a repository the site reads.
MATURITY = os.path.join(BUILD, "..", "doc", "images", "crazy-chicken.svg")

# The scripts the app is fetched with, served at the root for the one line that runs each.
INSTALLERS = ("install-mac.sh", "install-windows.ps1")


def has_diagram(text):
    """Whether a page has a Mermaid block; one shown as an example inside another fence is none."""
    opened = None
    for line in text.splitlines():
        fence = FENCE.match(line)
        if not fence:
            continue
        marks, info = fence.groups()
        if opened:
            if marks.startswith(opened) and not info.strip():
                opened = None
        elif re.match(r"(?:\{\s*\.)?mermaid\b", info):
            return True
        else:
            opened = marks
    return False


def with_diagrams(text):
    """The page's text, with the script that draws its diagrams when it has any."""
    return text + MERMAID if has_diagram(text) else text


def assemble(out, project, local, fetched):
    docs = os.path.join(out, "docs")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(os.path.join(docs, "images"))
    shutil.copyfile(MATURITY, os.path.join(docs, "images", "crazy-chicken.svg"))
    for script in INSTALLERS:
        shutil.copyfile(os.path.join(SITE_DOC, script), os.path.join(docs, script))
    shutil.copytree(os.path.join(fetched, "site"), docs, dirs_exist_ok=True)
    shutil.copyfile(FONTS, os.path.join(docs, "fonts", "fonts.css"))
    # Every repository read, with or without doc/: what an hourly run compares, so one with nothing to show does not
    # look changed at every hour.
    built, considered, unread, sections = [], [], [], {}
    for name, url, description in parts(project):
        checkout = os.path.join(out, "repositories", name)
        if name in local:
            # Only what the site reads: a whole checkout holds build output, and links into it that lead nowhere.
            os.makedirs(checkout)
            if os.path.isdir(os.path.join(local[name], "doc")):
                shutil.copytree(os.path.join(local[name], "doc"), os.path.join(checkout, "doc"))
            if os.path.isfile(os.path.join(local[name], "mkdocs.yml")):
                shutil.copyfile(os.path.join(local[name], "mkdocs.yml"), os.path.join(checkout, "mkdocs.yml"))
            taken = {"name": name, "ref": "local", "commit": "local"}
        else:
            try:
                taken = fetch(name, url, checkout)
            except subprocess.CalledProcessError as failed:
                log(f"cannot read {name}: {failed.stderr.strip() or failed}")
                unread.append(name)
                continue
        considered.append({k: taken[k] for k in ("name", "ref", "commit")})
        doc = os.path.join(checkout, "doc")
        if not os.path.isdir(doc):
            log(f"skipped {name}: no doc/ at {taken['ref']}")
            continue
        if not any(file.endswith(".md") for _, _, files in os.walk(doc) for file in files):
            log(f"skipped {name}: no page in doc/ at {taken['ref']}")
            continue
        repository = url.rsplit("/", 1)[1].removesuffix(".git")
        for root, _, files in os.walk(doc):
            for file in files:
                source = os.path.join(root, file)
                if left_out(source, doc):
                    continue
                target = os.path.join(docs, name, os.path.relpath(source, doc))
                os.makedirs(os.path.dirname(target), exist_ok=True)
                if file.endswith(".md"):
                    with open(source, encoding="utf-8") as read:
                        text = relinked(read.read(), source, doc, repository, taken["commit"])
                    text = with_diagrams(text)
                    with open(target, "w", encoding="utf-8") as write:
                        write.write(text)
                elif file.lower().endswith(ASSETS):
                    shutil.copyfile(source, target)
        taken.update(repository=repository, description=description or "")
        built.append(taken)
        section = nav_of(checkout, name)
        taken["first"] = first_page(section)
        sections[name] = section
    unread_stops(unread)
    own = site_pages()
    for page in own:
        shutil.copyfile(os.path.join(SITE_DOC, page), os.path.join(docs, page))
    first_tab, start = start_tab()
    os.makedirs(os.path.join(docs, "start"))
    for page in start:
        shutil.copyfile(os.path.join(START, page), os.path.join(docs, "start", page))
    with open(os.path.join(docs, "index.md"), "w", encoding="utf-8") as index:
        index.write(landing(built, docs))
    with open(os.path.join(docs, "parts.json"), "w", encoding="utf-8") as manifest:
        json.dump(considered, manifest, indent=1)
    nav, overviews = grouped(sections, {part["name"]: part["description"] for part in built})
    for page, text in overviews.items():
        target = os.path.join(docs, page)
        if os.path.exists(target):
            raise SystemExit(f"cannot write the tab's overview {page}: a repository's section already holds it")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as write:
            write.write(text)
    config = {"site_name": "Porelo", "site_url": SITE_URL, "repo_url": f"https://github.com/{ORG}",
              "docs_dir": "docs", "site_dir": "site", "theme": OWN_THEME, "extra_css": STYLES, "plugins": ["search"],
              "markdown_extensions": ["tables", "admonition", "attr_list", {"toc": {"permalink": True}}, DIAGRAMS],
              # The landing page is the site's root, where the title leads, and no tab of its own; the site's own
              # pages are reached from it, in no tab either.
              "strict": True, "not_in_nav": "\n".join(["/index.md", *(f"/{page}" for page in own)]), "nav": [first_tab, *nav]}
    with open(os.path.join(out, "mkdocs.yml"), "w", encoding="utf-8") as file:
        yaml.safe_dump(config, file, sort_keys=False, allow_unicode=True)
    return built


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True, help="the working directory, emptied first")
    parser.add_argument("--project-yml", help="read this file instead of porelo-project's on GitHub")
    parser.add_argument("--local", action="append", default=[], metavar="NAME=PATH",
                        help="take a repository from a checkout here instead of GitHub")
    parser.add_argument("--fetched", metavar="DIRECTORY",
                        help="where build/fetch.sh put the fonts and the script that draws the diagrams")
    parser.add_argument("--manifest", action="store_true",
                        help="print only what would be taken, as parts.json says it, and build nothing")
    args = parser.parse_args()
    project = project_yml(args.project_yml)
    if args.manifest:
        taken, unread = [], []
        for name, url, _ in parts(project):
            try:
                commit = git("ls-remote", url, "HEAD").split("\t")[0]
                taken.append({"name": name, "ref": "main", "commit": commit})
            except subprocess.CalledProcessError as failed:
                log(f"cannot read {name}: {failed.stderr.strip() or failed}")
                unread.append(name)
        unread_stops(unread)
        print(json.dumps(taken, indent=1))
        return
    if args.fetched is None:
        parser.error("--fetched is needed to build: fill a directory with build/fetch.sh")
    local = dict(entry.split("=", 1) for entry in args.local)
    for part in assemble(args.out, project, local, args.fetched):
        log(f"took {part['name']} at {part['ref']} ({part['commit'][:12]})")


if __name__ == "__main__":
    main()
