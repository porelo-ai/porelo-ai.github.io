# porelo-ai.github.io

<img src="doc/images/crazy-chicken.svg" width="350" alt="Crazy chicken - just hatched">

> **Crazy chicken - just hatched.** Interfaces, formats and even the purpose may change any day. Use it only to try
> ideas, never to build on.

The documentation of every part of Porelo as one site: **<https://porelo-ai.github.io>**.

- **Each repository keeps its documentation in its own `doc/`**, where its code is, and checks it there.
- **This repository only collects it**; written here are only how the site is put together, its home page and the
  tabs' overviews.
- **On the site within the hour:** a page added to porelo's `doc/` appears in the tab *Porelo* within the hour of its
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
- **The scripts that get the app** are `doc/install-mac.sh`, for macOS's own bash 3.2, and `doc/install-windows.ps1`, for
  Windows PowerShell 5.1 and newer. Each is served at the site's root and checks what it downloads before it uses it.

`build/site.py` does the collecting, with `sources.py` (the repositories and `project.yml`), `links.py`, `nav.py` and
`pages.py` beside it; the menu's tabs, its first tab, the home page's ways in and the theme are the tables
`build/groups.yml`, `build/start.yml`, `build/ways-in.yml` and `build/theme.yml`, and a missing key, an unknown key or a wrong type in one stops the build,
naming the file and the key. `.github/workflows/site.yml` runs it, builds with Zensical, strict, checks with
`build/check_images.py` that every image a page shows is in the site, with `build/check_diagrams.py` that every
diagram is drawn by the site's own script and with `build/check_hosts.py` that no page loads anything from another
host, and publishes with GitHub Pages. Zensical reads the `mkdocs.yml` the collector writes; the theme is Material's,
by configuration but for one template, `build/theme/partials/source.html`, the link to GitHub: a tab per kind of part
(Porelo, Agents, Build Readers, Messaging, Apps, Host, Internal), each repository a section beneath its tab, search,
light or dark as the reader's system says, and tables that wrap. A tab that shows more than one repository opens on an
overview: its text is `doc/groups/<tab>.md` here, or `<page>.md` where `build/groups.yml` gives the tab a `page`, a
page that says what the group is for, how its parts are installed and, last, how it works, and the collector puts a
line per repository with its description from `project.yml` where the page's `<!-- the repositories -->` stands. The
home page's text is `doc/home.md`, in the same order; the collector puts a way in for each kind of reader and the
table of the parts at its two markers.

## What the workflow may do

It holds no secret: every repository the site is made of is public and read without a credential. Each job holds only
GitHub's own token for the run, with the rights it needs:

| Job | What it does | Its rights |
|---|---|---|
| `check` | runs the tests, checks a push's commit messages and asks whether a repository moved | reads this repository |
| `build` | collects the pages, builds the site, checks it and hands it on | reads this repository |
| `prune` | deletes older cache entries and runs nothing that was fetched | `actions: write` |
| `publish` | puts the built site on GitHub Pages | `pages: write` and `id-token: write` |

- **It builds** on a push to `main` that changes more than `.github/` and `porelo.yml`, every night and when started
  by hand. Every hour it builds only when a repository's default branch moved since what the site shows: `parts.json`
  on the site says what that is, and a run that finds the same in the Actions cache ends.
- **It publishes** what it built from `main` when every check passed, and only while the repository variable
  `PUBLISH` is `true`.
- **What it fetches is kept in the Actions cache**, each entry named after the file that pins it, and only the newest
  of each: Maven's local repository, the wrapper's Maven, GraalVM, the pinned Python packages, the fonts and the
  script that draws the diagrams.

## Contributing

[Contributing](CONTRIBUTING.md), and [reporting a vulnerability](SECURITY.md).

## Licence
GNU General Public License v3.0 or later — see [LICENSE](LICENSE).
