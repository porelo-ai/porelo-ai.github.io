# porelo-ai.github.io

<img src="doc/images/crazy-chicken.svg" width="350" alt="Crazy chicken - just hatched">

> **Crazy chicken - just hatched.** Interfaces, formats and even the purpose may change any day. Use it only to try
> ideas, never to build on.

The documentation of every part of Porelo as one site: **<https://porelo-ai.github.io>**.

- **Each repository keeps its documentation in its own `doc/`**, where its code is, and checks it there.
- **This repository only collects it**; written here are only how the site is put together, its home page and the
  tabs' overviews.
- **On the site within the hour:** a page added to porelo's `doc/` appears in porelo's tab within the hour of its
  push.

## Building it on your own computer

```sh
python3 -m venv .venv && .venv/bin/pip install --no-deps --require-hashes -r build/requirements.txt
bash build/fetch.sh /tmp/fetched                                   # the fonts and the diagrams' script
.venv/bin/python build/site.py --out /tmp/site --fetched /tmp/fetched      # from GitHub, as the workflow does
.venv/bin/python build/site.py --out /tmp/site --fetched /tmp/fetched --local core=../porelo \
    --project-yml ../porelo-project/project.yml
.venv/bin/zensical serve --config-file /tmp/site/mkdocs.yml
```

`--local NAME=PATH` takes a repository from a checkout instead of GitHub, to see a change before it is pushed.

## How the site is built

- **Which repositories, in which order:** those `porelo-ai/porelo-project`'s `project.yml` names under
  `repositories`, in that order, and the project's own last, as the one of least interest to a user. A
  repository without `doc/` is left out, and the run's log says so; one that cannot be read fails the build, so a
  site with a part missing is never published.
- **Which state of each:** its default branch, so a page appears within the hour of a push; the start page says
  at which commit.
- **A section's order** is the `nav` of the repository's own `mkdocs.yml`; without one, its `index.md` and then
  its other pages by name. Only pages and images are taken from `doc/`.
- **A link that leaves `doc/`** (to the README, to a source file) points at that file in its repository, at the
  commit the section was built from.
- **A repository's decisions stay in the repository:** `doc/decisions.md` is left out of the site and its `nav`, and
  a link to it points at that file in its repository, the same way.
- **A Mermaid block is drawn as a diagram**; only a page with one loads the script that draws it.
- **A reader's browser asks no third party:** the site serves its fonts and that script itself, pinned in
  `build/fetched.properties` and fetched by `build/fetch.sh`, each with its license beside it.
- **When:** every night and by hand, always; every hour, only when a default branch moved since what the site
  shows (`parts.json` on the site says what that is).

`build/site.py` does the collecting, with `sources.py` (the repositories and `project.yml`), `links.py`, `nav.py` and
`pages.py` beside it; the menu's tabs, the home page's ways in and the theme are the tables `build/groups.yml`,
`build/ways-in.yml` and `build/theme.yml`, and a missing key, an unknown key or a wrong type in one stops the build,
naming the file and the key. `.github/workflows/site.yml` runs it, builds with Zensical, strict, checks with
`build/check_images.py` that every image a page shows is in the site, with `build/check_diagrams.py` that every
diagram is drawn by the site's own script and with `build/check_hosts.py` that no page loads anything from another
host, and publishes with GitHub Pages. Zensical reads the `mkdocs.yml` the collector writes; the theme is Material's,
by configuration but for one template, `build/theme/partials/source.html`, the link to GitHub: a tab per kind of part
(porelo, agents, build readers, messaging, ui, host, internal), each repository a section beneath its tab, search,
light or dark as the reader's system says, and tables that wrap. A tab that shows more than one repository opens on
an overview: its text is `doc/groups/<tab>.md` here, a page that says what the group is for, how its parts are
installed and, last, how it works, and the collector puts a line per repository with its description from
`project.yml` where the page's `<!-- the repositories -->` stands. The home page's text is `doc/home.md`, in the same
order; the collector puts a way in for each kind of reader and the table of the parts at its two markers.

## What the workflow may do

It reads the other repositories, writes this repository's Pages and deletes its own older cache entries; nothing
else.

- **Built and checked from now on, published once the repositories are public** (2026-10-04): every run that finds something
  moved builds the whole site strict (an hourly run that finds the last build's manifest unchanged builds nothing); the deploy runs only where the repository variable `PUBLISH` is `true`, set once the repositories
  are public.
- **Its one secret, until then:** `PORELO_DOCS_READ`, a fine-grained token with **Contents: read** (and the
  Metadata: read that comes with it) on the Porelo repositories. Once they are public it is deleted, with the lines
  that name it.
- **An hourly run builds only when something moved:** the last build's manifest is kept in the Actions cache, and
  a run that finds the same one has nothing to do.
- **Packages from the cache, only the newest entry of each:** Maven's local repository, the wrapper's Maven, the
  pinned Python packages, the fonts and the script that draws the diagrams are kept in the Actions cache, each keyed by the
  file that pins it. A job of its own, which fetches and runs nothing else, holds Actions: write only to delete
  every entry older than the newest.

## Contributing

[Contributing](CONTRIBUTING.md), and [reporting a vulnerability](SECURITY.md).

## Licence
GNU General Public License v3.0 or later — see [LICENSE](LICENSE).
