"""A section's navigation: the repository's own mkdocs.yml nav, or else its pages by name."""

import os
import re

import yaml

from links import LEFT_OUT


def nav_of(checkout, name):
    """The section's order: the repository's own mkdocs.yml nav, prefixed with its directory here."""
    own = os.path.join(checkout, "mkdocs.yml")
    if os.path.isfile(own):
        with open(own, encoding="utf-8") as file:
            config = yaml.load(file, Loader=yaml.BaseLoader) or {}
        if config.get("nav"):
            return prefixed(without_left_out(config["nav"]), name)
    pages = sorted(page for page in os.listdir(os.path.join(checkout, "doc")) if page.endswith(".md")
                   and page != LEFT_OUT)
    if "index.md" in pages:
        pages.remove("index.md")
        pages.insert(0, "index.md")
    return [f"{name}/{page}" for page in pages]


def without_left_out(nav):
    """The nav with every entry for the left-out page taken out, and a section that held only it."""
    if isinstance(nav, str):
        return None if nav == LEFT_OUT else nav
    if isinstance(nav, list):
        kept = [entry for entry in (without_left_out(entry) for entry in nav) if entry not in (None, [], {})]
        return kept
    kept = {title: entry for title, entry in ((title, without_left_out(entry)) for title, entry in nav.items())
            if entry not in (None, [], {})}
    return kept or None


def first_page(nav):
    if isinstance(nav, str):
        return nav
    for entry in (nav if isinstance(nav, list) else nav.values()):
        found = first_page(entry)
        if found:
            return found
    return None


def prefixed(nav, name):
    if isinstance(nav, str):
        return nav if re.match(r"^[a-z]+://", nav) else f"{name}/{nav}"
    if isinstance(nav, list):
        return [prefixed(entry, name) for entry in nav]
    return {title: prefixed(entry, name) for title, entry in nav.items()}
