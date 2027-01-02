# Your computer

You work alone, with the agents on your own computer. Go through the steps in this order, and stop wherever you have
what you need: after step 3 you have your first approved change.

## 1. Install Porelo

| Your computer | With the window | In the terminal alone |
|---|---|---|
| Linux | [Linux](../frontend/linux.md) | [Getting started](../core/getting-started.md#1-install) |
| Windows | [Windows](../frontend/windows.md) | [Getting started](../core/getting-started.md#1-install), inside WSL |
| Mac with Apple silicon | [macOS](../frontend/macos.md) | [Getting started](../core/getting-started.md#1-install), inside a Lima VM |

The window is *Porelo Control Tower*. It does what the command line does, and you can use both side by side.

Watch: [Install Porelo](https://porelo.ai/videos-alone.html#install) (1:46, in the terminal)

## 2. Give an agent its first task

Commit what the agent should start from, then:

- **In the window:** press *New work*, and choose the machine and a repository. See
  [First steps](../frontend/index.md#first-steps).
- **In the terminal:** run `porelo task start` in your checkout. See
  [Start a task](../core/getting-started.md#5-start-a-task).

The first time, the agent asks you to sign in. The sign-in is kept in Porelo's vault, never in the container. What each
agent can do and which sign-ins it takes is on [its own page](../groups/agents/index.md).

Watch: [Work with an agent](https://porelo.ai/videos-alone.html#work-with-agent) (3:49) ·
[One task, several repositories](https://porelo.ai/videos-alone.html#start-in-window) (2:42)

## 3. Read the change and decide

Nothing reaches your checkout before you have read it and said yes.

- **In the window:** open the work under *Needs you*.
- **In the terminal:** run `porelo approve` in your checkout. See
  [Review and approval](../core/getting-started-details.md#review-and-approval).
- **In IntelliJ:** see [Using the plugin](../intellij/using.md).

A question of the agent or a held message waits for you in the same way. A connection to a
bare IP address the project does not allow does not: Porelo asks you once, and without an answer within 60 seconds it stays
blocked. A host name the project does not allow is never asked about; it
just does not resolve. See [When something is blocked](../core/getting-started.md#when-something-is-blocked).

Watch: [Review in IntelliJ](https://porelo.ai/videos-alone.html#review-in-intellij) (0:56) ·
[Look at the page before I approve it](https://porelo.ai/videos-alone.html#look-at-page) (2:44) ·
[Review a colleague's pull request](https://porelo.ai/videos-alone.html#review-pull-request) (3:34)

## 4. Let agents talk to each other

Agents that build parts of the same thing can ask each other while they work, and you can read along. Every message an
agent sends passes a filter first.

1. Install [the Matrix transport and its homeserver](../matrix/index.md).
2. Read [Messages between tasks](../core/messages.md): how a task is addressed, and what happens to a message that is
   held.

Watch: [Agents talk in a chat](https://porelo.ai/videos-alone.html#agents-in-chat) (5:03)

## 5. Put several repositories into a project

A project is one file, `project.yml`. It names the repositories, the image, the addresses a task may reach and the
security class.

1. Start with [A project of your own](../core/getting-started.md#8-a-project-of-your-own).
2. Look up a setting in [The project file](../core/project-file.md).
3. Choose between `offline`, `guarded` and `online` with [Security classes](../core/security.md).

Watch: [Work with a project](https://porelo.ai/videos-alone.html#work-with-project) (4:06)

## 6. Plan with stories and a board

The planner reads your stories from the tracker, shows them on a board and starts the tasks for them.

1. Turn it on: [Porelo Planner](../planner/index.md#how-it-is-installed).
2. Connect your stories: [Keeping a project in GitHub Issues](../planner/github-project.md). Stories on GitHub need a
   repository that belongs to an organization there, not to a personal account.
3. Work with [the board](../planner/board.md).

Watch: [From Idea to Story](https://porelo.ai/videos-alone.html#assistant-to-story) (2:48) ·
[From Story to Finished Change](https://porelo.ai/videos-alone.html#idea-to-finished) (5:12)

## Where to go next

- **Your computer gets too slow, or should be closed while agents work:** [The host](host.md).
- **Look something up:** [Commands](../core/commands.md), [FAQ](../core/faq.md),
  [What a task can reach](../core/reach.md).
- **Take Porelo off again:** [Removing Porelo](../core/getting-started.md#removing-porelo).
