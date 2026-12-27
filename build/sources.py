"""Fetching the repositories and reading project.yml: which repositories the site is made of, and what each holds.

The list of repositories, and their order, is porelo-project's project.yml: its `repositories`, each with the
`central` address it is reached at, read in its https form; one with no GitHub address stops the build. For each, the
default branch is taken. Reads only, and with no credential, since every one of them is public. A repository that cannot
be read fails the build, naming it. The YAML tables beside the modules are read here too, and checked.
"""

import os
import re
import subprocess
import sys
import tempfile

import yaml

ORG = "porelo-ai"
SELF = "porelo-ai.github.io"
PROJECT = "porelo-project"
PROJECT_URL = f"https://github.com/{ORG}/{PROJECT}.git"
SITE_URL = "https://porelo-ai.github.io/"
PROJECT_DESCRIPTION = "How Porelo is developed as one project over these repositories, and what belongs to all of them"


# A transfer below 1 KiB/s for this long is a stall, which ends git, as in the shared download rule.
STALL_SECONDS = 60


def log(message):
    print(message, file=sys.stderr, flush=True)


def git_env():
    """git's environment: no credential, and never a prompt for one, so a repository that is not public fails at once.

    No configuration but this: not the user's, not the system's, and - as git() runs nowhere else - not that of the
    repository it was started in, where a workflow's checkout may keep a credential of its own. An empty GIT_ASKPASS
    keeps git from every program that asks in a window; without a home it finds no .netrc.
    """
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               HOME=os.devnull)
    settings = {"http.lowSpeedLimit": "1024", "http.lowSpeedTime": str(STALL_SECONDS)}
    env["GIT_CONFIG_COUNT"] = str(len(settings))
    for index, (key, value) in enumerate(settings.items()):
        env.update({f"GIT_CONFIG_KEY_{index}": key, f"GIT_CONFIG_VALUE_{index}": value})
    return env


def git(*args, cwd=None):
    """Runs git, in `cwd` or else in a directory outside every repository, so no repository's config applies."""
    return subprocess.run(["git", *args], cwd=cwd or tempfile.gettempdir(), env=git_env(), check=True,
                          capture_output=True, text=True).stdout


def unread_stops(unread):
    """Stops the build, naming every repository that could not be read; nothing is published without them."""
    if unread:
        raise SystemExit("cannot build the site, these repositories could not be read: " + ", ".join(unread))


def project_yml(path):
    if path:
        with open(path, encoding="utf-8") as file:
            return yaml.safe_load(file)
    # By git, as every repository is read: GitHub's API lets a caller without a credential ask only a few times an hour,
    # counted for all who share its address.
    with tempfile.TemporaryDirectory() as where:
        try:
            fetch(PROJECT, PROJECT_URL, where)
        except subprocess.CalledProcessError as failed:
            raise SystemExit(f"cannot build the site, {PROJECT}, which lists the repositories, could not be read: "
                             f"{failed.stderr.strip() or failed}") from failed
        try:
            with open(os.path.join(where, "project.yml"), encoding="utf-8") as file:
                project = yaml.safe_load(file)
        except (OSError, ValueError, yaml.YAMLError) as failed:
            raise SystemExit(f"cannot build the site, {PROJECT}'s project.yml could not be read: {failed}") from failed
        if not isinstance(project, dict):
            raise SystemExit(f"cannot build the site, {PROJECT}'s project.yml holds no mapping")
        return project


def https(address):
    """A GitHub address in any of git's spellings, as one https address in lower case.

    git@github.com:org/name.git, ssh://git@github.com[:port]/org/name.git and https://github.com/org/name, each
    with or without .git and a closing slash; GitHub reads an owner and a name in any case.
    """
    match = re.match(r"(?:git@github\.com:|ssh://git@github\.com(?::\d+)?/|https://github\.com/)"
                     r"([^/]+/[^/]+?)(?:\.git)?/?$", address or "", re.IGNORECASE)
    return f"https://github.com/{match.group(1).lower()}.git" if match else None


def parts(project):
    """Every repository the project names, in its order, and the project's own repository last.

    Last because it is organizational, of little interest to someone who uses Porelo; the menu
    and the start page follow this order.
    """
    listed = project.get("repositories") or {}
    if not listed:
        # The project's own pages alone, published green, when the key is renamed or moved.
        raise SystemExit("cannot build the site, project.yml lists no repositories")
    found, unnamed = [], []
    for name, repository in listed.items():
        url = https((repository or {}).get("central"))
        if url is None:
            unnamed.append(name)
            continue
        found.append((name, url, (repository or {}).get("description", "")))
    if unnamed:
        # A site built without them would be published green and as good as empty.
        raise SystemExit("cannot build the site, project.yml gives these repositories no GitHub central address: "
                         + ", ".join(unnamed))
    # Not project.description: that says what Porelo is, and beside this repository it read as if it were the box.
    found.append((PROJECT, PROJECT_URL, PROJECT_DESCRIPTION))
    return [part for part in found if not part[1].endswith(f"/{SELF}.git")]


def fetch(name, url, where):
    """Checks a repository out into `where`, at its default branch; returns what was taken."""
    git("init", "-q", where)
    git("fetch", "-q", "--depth=1", url, "HEAD", cwd=where)
    git("checkout", "-q", "FETCH_HEAD", cwd=where)
    commit = git("rev-parse", "HEAD", cwd=where).strip()
    return {"name": name, "ref": "main", "commit": commit}


def read_table(path, shape):
    """The YAML file at `path`, stopping the build, naming the file and the key, on a key missing, a key unknown or a
    value of the wrong type. A shape is a type, a one-element list of the shape of each item, or a dict of key to shape,
    where a key ending in `?` may be left out.
    """
    with open(path, encoding="utf-8") as file:
        value = yaml.safe_load(file)

    def stop(where, what):
        raise SystemExit(f"{os.path.relpath(path)}: {where or 'the file'} {what}")

    def check(value, shape, where):
        if isinstance(shape, dict):
            if not isinstance(value, dict):
                stop(where, f"must be a mapping, not {type(value).__name__}")
            known = {key.removesuffix("?"): each for key, each in shape.items()}
            for key in known.keys() - value.keys():
                if f"{key}?" not in shape:
                    stop(where, f"lacks the key {key}")
            for key in value.keys() - known.keys():
                stop(where, f"has the unknown key {key}")
            for key, each in known.items():
                if key in value:
                    check(value[key], each, f"{where}.{key}" if where else key)
        elif isinstance(shape, list):
            if not isinstance(value, list) or not value:
                stop(where, "must be a list with an entry")
            for index, item in enumerate(value):
                check(item, shape[0], f"{where}[{index}]")
        elif not isinstance(value, shape) or isinstance(value, bool):
            stop(where, f"must be a {shape.__name__}, not {type(value).__name__}")

    check(value, shape, "")
    return value
