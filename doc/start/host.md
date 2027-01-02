# The host

A host is a server that runs your agents, so that work goes on while your computer is closed. You can use it alone or
with several people.

| | For you alone | For several people |
|---|---|---|
| **You need** | a server and an SSH key | a server, an SSH key and a Porelo organization |
| **Set up by** | you | a Machine Admin of the organization |
| **Start with** | [A host for you alone](#a-host-for-you-alone) | [A host for several people](#a-host-for-several-people) |
| **Somebody set it up already** | | [Your first day on a host](#your-first-day-on-a-host) |

## Choose a server

- **To start:** 4 CPUs, 16 GB of memory and a 150 GB NVMe SSD, with a fresh Ubuntu 26.04. That is enough for one person
  with one or two agents and no forge.
- **For more:** press *Which server do I need?* on *My machines* in the window, or read
  [Which server for what](../host/machines.md).

The sizes are calculated. None of them has been tried under full load yet.

## A host for you alone

1. Order the server with your SSH key, and note its address and its SSH host key.
2. In the window, press *Add a machine…* and choose *A machine I reach over SSH*.
3. Compare the SSH host key with the one your provider names.
4. As its use, choose *It is a server for my work with Porelo*.
5. Choose the agents and parts you want, read what will run, and start.

Every page of the wizard is explained in [Adding a machine](../frontend/index.md#adding-a-machine). From then on you work
as on [your computer](computer.md), and choose the server as the machine in *New work*.

Watch: [Set up a rented server in the window](https://porelo.ai/host.html#set-up) (2:42)

## A host for several people

An organization comes first. It is a Git repository on your central forge, such as GitHub, and says who belongs to it,
which machines and projects it has, and who may do what. [The roles](../core/roles.md#the-roles) are explained there.

| Step | Who | In the window | In the terminal |
|---|---|---|---|
| 1. Make your card, which is your signed identity | the first person | *Make my card…* | `porelo identity create --login LOGIN --name "NAME" --key FILE.pub` |
| 2. Create the organization in an empty repository | the first person, an owner of the organization on the forge | *Create an organization…* | `porelo org create ADDRESS` |
| 3. Accept the people who ask to join, as in steps 1 to 3 of [Your first day on a host](#your-first-day-on-a-host) | Organization Admin | only in the terminal | `porelo org person proposals`, then `porelo org person accept LOGIN` |
| 4. Name the server and its first Machine Admin | Organization Admin | *Add a machine* in the organization | `porelo org host add HOST --admin LOGIN` |
| 5. Set the server up | Machine Admin | *Add a machine…* in the title bar, or *Set up this machine…* on the machine's row in the organization; as its use, choose *It is a server for several people of an organization*. See [Preparing a server](../frontend/server.md#preparing-a-server) | made for the window; by hand with [porelo-host](../frontend/porelo-host.md#each-server) |
| 6. Add a project with its first admin | Organization Admin | *Projects* in the organization, *Add a project* | `porelo org project add PROJECT --admin LOGIN` |
| 7. Create the project's Git repository | a Project Admin who may create repositories in the organization on the forge | *Create the project's Git repository* on the project's row | `porelo project create-repository PROJECT` |
| 8. Put the project on the server | Machine Admin | *Put it on a machine…* in the menu of the project's row; the window then asks once for your token for the forge | `porelo org host carry HOST PROJECT` |
| 9. Add them to the project | Project Admin | *Add a member* in the project | `porelo project member add PROJECT LOGIN --role developer` |

- **Before step 1**, add your SSH key, an Ed25519 one, to your account on the forge. A first card needs a key the forge
  lists, and your SSH agent has to hold it. KeePassXC can keep the key and serve it to the agent.
- **Before step 2**, `porelo org create ADDRESS --check` says what is still missing and changes nothing. In the window,
  *What does creating it need?* in the dialog shows the same.
- **Step 3 comes first for everybody you name later**, as an admin or as a member: without an accepted card the
  window does not offer them, and the commands refuse them.
  Whoever names only themselves goes straight on to step 4.
- **A further Project Admin** is added by an Organization Admin, with `--role admin`.
- **Roles do not add up.** An owner who also wants to manage projects or a machine lists themselves for that role too.
- **Name the number of people in step 5**, under *How many people work on it*. The memory is shared out evenly by it.
- **Step 7 falls away** where the Organization Admin names themselves as the Project Admin: then *Add a project* creates the
  repository too, and so does `porelo org project add` with `--create-repository`. In the window this needs Porelo's
  service running on your own computer, which `porelo setup` starts.
- **The server follows the organization by itself.** You make no account on it by hand.

Each command is explained in [Commands in detail](../core/commands-details.md#org), and accepting a card in
[Joining an organization](../core/roles.md#joining-an-organization).

## Your first day on a host

Somebody runs a host and wants you on it. You need the address of the organization's repository, and an account on the
forge it lies on that may read this repository.

1. **Install the window** on your computer: [Linux](../frontend/linux.md), [Windows](../frontend/windows.md) or
   [macOS](../frontend/macos.md). You need no AI agent and no container on your own computer for this.
2. **Choose the organization** with *Choose a Porelo organization…* and its address. The window shows the forge's SSH host
   key for you to compare, and asks for your token for the forge.
3. **Make your card** with *Make my card…* under *My cards & keys*. The card needs an Ed25519 SSH key that your account on the
   forge lists already and your SSH agent holds. KeePassXC can keep the key and serve it to the agent.
   - **You may push to the organization's repository:** the card is filed there, and you are in.
   - **You may not:** the window keeps your card on your computer, and you propose it in a terminal, as below. An
     Organization Admin then accepts you.
4. **Wait until you are in a project.** Once a Project Admin has added you, the host makes your account by itself. That
   can take up to five minutes. If you still cannot connect after that, ask a Machine Admin: the host may be full, or still
   wait for a token for the forge.
5. **Connect** to the machine in the window, with *Connect* on the machine's row.
6. **Start your first work** with *New work*, and sign in to your agent. The sign-in goes into your own vault on the host.

**To propose your card in a terminal**, you need Porelo on your computer. On a new one, make your vault first and put your
token for the forge into it:

```bash
porelo vault init
porelo credentials declare --id central-forge --instance git@https://forge.example.org/ --holder PERSON --kind token
porelo org join
```

Type `PERSON` as it stands, and put your forge's address in place of `https://forge.example.org/`. The second command then
asks for the token and does not show what you type. Never write the token into the command itself.

The last command prints `proposed` and the address of the pull request. See
[Joining an organization](../core/roles.md#joining-an-organization).

From here on you work as on [your computer](computer.md#2-give-an-agent-its-first-task). Your card lasts 30 days, and the
window offers to [renew it](../frontend/server.md#renewing-your-card).

## What is yours, and what is shared

| Yours | Shared |
|---|---|
| your account and home directory | the machine, and one version of Porelo |
| your tasks, containers and images | the forge, with a private area for each project |
| your vault with your keys and sign-ins | builds, and the packages they make |
| your plans | the VMs for builds |
| an even share of the memory | the chat server, each with their own access |

**A Machine Admin has root on the host**, and can read [its telemetry](../host/telemetry.md): who works when, and on which
task. Work only on a host whose admins you trust.

## How work leaves the host

With the host's own forge and a project of the class `online`, people decide twice:

1. An agent's push goes to a branch of its own on the host's forge, which builds it.
2. **A person reads the pull request and merges it** on the host.
3. **A person sends the merged work on** to the central forge, such as GitHub, with `porelo host push PROJECT` or in the
   window, with *Bring it to central…* and then *Bring them to central*.

See [The local forge](../host/local-forge.md). Other ways, with and without a forge on the host, are in
[Ways of working](../core/way-of-working.md).

## Keep it running, and give it back

- **Nothing on the host is backed up by Porelo.** Work that lies only there is lost with it, so send finished work on. See
  [If the host is lost](../host/local-forge.md#if-the-host-is-lost).
- **Keep the server's identity** while it stands, so that a new server can take its place:
  [A lost server](../frontend/porelo-host.md#a-lost-server).
- **Give it back:** [Taking Porelo off a server](../frontend/server.md#taking-porelo-off-a-server) says first what would be
  lost. Ending the contract with your provider is your own step.
