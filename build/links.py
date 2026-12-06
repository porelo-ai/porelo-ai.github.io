"""Rewriting links: one that leaves doc/ or reaches a page the site leaves out points at the file in its repository."""

import os
import re

from sources import ORG

LINK = re.compile(r"(\]\()([^)\s]+)(\))")

# A link inside raw HTML, which leaves doc/ as a Markdown link does.
HTML_LINK = re.compile(r"""(<[a-zA-Z][^>]*?\s(?:src|href)=")([^"]+)(")""")


# A repository's decisions stay in the repository: the site leaves the page out and links it there.
LEFT_OUT = "decisions.md"


def left_out(path, doc):
    return os.path.normpath(path) == os.path.normpath(os.path.join(doc, LEFT_OUT))


def relinked(text, page, doc, repository, commit):
    """Links that leave doc/, or reach a page the site leaves out, point at the file in the repository, at the commit
    the section was built from."""

    def one(match):
        target = match.group(2)
        if re.match(r"^[a-z][a-z0-9+.-]*:|^#|^/", target):
            return match.group(0)
        path, _, anchor = target.partition("#")
        resolved = os.path.normpath(os.path.join(os.path.dirname(page), path))
        inside = resolved == os.path.normpath(doc) or resolved.startswith(os.path.normpath(doc) + os.sep)
        if inside and not left_out(resolved, doc):
            return match.group(0)
        relative = os.path.relpath(resolved, os.path.dirname(doc))
        return (f"{match.group(1)}https://github.com/{ORG}/{repository}/blob/{commit}/{relative}"
                f"{'#' + anchor if anchor else ''}{match.group(3)}")

    def html(match):
        target = match.group(2)
        if re.match(r"^[a-z][a-z0-9+.-]*:|^#|^/", target):
            return match.group(0)
        moved = one(re.match(r"(\]\()(.*)(\))", f"]({target})"))
        # One inside doc/ stays as written: Zensical moves it for a page served one directory lower.
        return f"{match.group(1)}{moved[2:-1]}{match.group(3)}"

    return HTML_LINK.sub(html, LINK.sub(one, text))
