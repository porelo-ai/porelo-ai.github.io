# Porelo

<img src="images/crazy-chicken.svg" width="350" alt="Crazy chicken - just hatched">

> **Crazy chicken - just hatched.** Interfaces, formats and even the purpose may change any day. Use it
> only to try ideas, never to build on.

Porelo lets an AI coding agent work on your code without letting it loose on your machine.

- **A locked-down container per task**, reaching only the parts of the network its project allows.
- **No passwords or keys in it**: they stay on your machine.
- **Nothing reaches your repository by itself**: what the agent hands back waits until you have read it and said
  yes.

For example, a test in your repository fails: `porelo task start --agent claude` in your checkout starts Claude Code in such a
container, it fixes the test there, and `porelo approve` shows you its change and asks before it reaches your
checkout.

## How to install it

Porelo runs on Linux (Ubuntu 26.04, Debian 13, and Fedora 43 and 44, and on Windows in a WSL distribution of one of
them), from its own package repository: [Getting started](core/getting-started.md) gives the commands, from nothing to a first approved change.
The window, the agents and the other parts each say on their own page how they are installed.

## Where to read on

<!-- ways in -->

**If you want Porelo to work at GitHub as you**  
[Porelo's GitHub App](github-app.md) - what it may do, how you sign in, and how to remove it; an organization
can register [its own](github-app-own.md).

## The parts

This site holds the documentation of every part of Porelo, each taken from its own repository at the commit shown.

<!-- the parts -->
