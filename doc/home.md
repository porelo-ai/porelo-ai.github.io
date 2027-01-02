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

## Where to start

- **[Your computer](start/computer.md)**: you work alone, from the installation to your first approved change and on to
  several agents.
- **[The host](start/host.md)**: a server for your agents, for you alone or for several people.
- **[The cloud](start/cloud.md)**: a whole team on the same work. Coming soon.

Not sure? [Which stage fits you?](start/index.md)

## How to install it

You install *Porelo Control Tower*, the app that shows you what your agents do, and Porelo itself, which runs them.
Choose your computer:

- **[Linux](frontend/linux.md)**: the app and Porelo itself both run directly on Ubuntu 26.04, Debian 13, Fedora 43 and
  Fedora 44. To work in a terminal, without the app, follow [Getting started](core/getting-started.md), from nothing to
  a first approved change.
- **[Windows](frontend/windows.md)**: the app runs on Windows, and Porelo itself in a WSL distribution, where the app
  sets it up.
- **[macOS](frontend/macos.md)**: the app runs on a Mac with Apple silicon, and Porelo itself in a Lima VM the app sets
  up.

The agents and the other parts each say on their own page how they are installed.

## Where to read on

<!-- ways in -->

**If you want Porelo to work at GitHub as you**  
[Porelo's GitHub App](github-app.md) - what it may do, how you sign in, and how to remove it; an organization
can register [its own](github-app-own.md).

## The parts

This site holds the documentation of every part of Porelo, each taken from its own repository at the commit shown.

<!-- the parts -->
