# Porelo's GitHub App

Porelo's GitHub App lets Porelo work at GitHub as you: it pushes a task's branch, opens its pull request, reads the
build, answers in the review and keeps your issues and your organization's project board, with a token you grant in
your browser.

- **It acts only as you**, never as an account of its own, and only where you yourself have access.
- **It runs no server.** There is no webhook and no callback address, and Porelo sends nothing to anyone but
  GitHub.
- **Nothing secret ships with it.** Porelo carries only the app's public client id. The app has no client secret,
  and the file of the private key GitHub requires was deleted as soon as it was made; GitHub keeps only its public
  half. So nobody can act as the app itself.
- **Your token stays on your machine**, encrypted in your vault, and is never printed.
- **Your organization can use its own app instead**: [Your own GitHub App for Porelo](github-app-own.md) shows how
  to register one with the same settings.

For example, a task of yours finished a fix: Porelo pushes its branch to your repository and opens the pull request
under your name, and a reviewing task's comments appear there as yours.

## Signing in

You want Porelo to reach your repositories at github.com.

1. Run `porelo credentials sign-in --instance github@https://github.com/`.
2. Porelo shows a code. Open [github.com/login/device](https://github.com/login/device) in any browser and type
   the code.
3. GitHub shows where and when the sign-in was asked for. Check that it was you, just now, and choose Authorize; the
   button becomes active only after a few seconds.
4. Porelo asks GitHub which account the new token belongs to and stores it in your vault. Its last line names
   the credential, the account and `confirmed`.

- **`--account LOGIN`** makes sure you signed in as that account: a token of any other account is refused and
  nothing is stored.
- **`--id ID`** replaces an existing credential, for example after you revoked the old one.
- **Porelo talks only to GitHub during the sign-in.** An address outside the instance you named is refused before
  you are asked to do anything.

The app must also be installed on the account or organization that owns the repositories, choosing which
repositories it may reach. A token reaches only what both you and the app can reach: GitHub says it "only has
permissions that both the user and the app have" ([GitHub: generating a user access
token](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-a-user-access-token-for-a-github-app)).

In detail: [credentials sign-in](core/commands-details.md) and [a credential made by signing
in](core/credentials-details.md).

## What each permission is for

The app asks for the repository permissions below and for two of the organization: its projects and its issue
fields. It asks for no Administration, Members, Commit statuses or Checks, and for no account permission.

| Permission | Access | What Porelo does with it |
|---|---|---|
| Contents | read | Reads a branch's head and the base two branches share. |
| Contents | write | Pushes a task's branch over https. |
| Pull requests | read | Reads pull requests, reviews, review comments, review threads and the merge commit. |
| Pull requests | write | Opens a pull request, writes a review comment and its reply, resolves a review thread. |
| Actions | read | Reads a build's status, its jobs and their logs. |
| Workflows | read and write | Pushes a branch whose change edits a file under `.github/workflows`. |
| Issues | read | Reads issues, their comments, labels, sub-issues and the issues that block them. |
| Issues | write | Opens, edits, closes and reopens an issue; writes a comment; links a sub-issue or a blocking issue and orders sub-issues; sets an issue's labels and field values; keeps the repository's labels. |
| Metadata | read | Reads the repository itself. Every GitHub App has it. |

| Organization permission | Access | What Porelo does with it |
|---|---|---|
| Projects | read | Reads the project board's fields, items and their values, and whether the board changed. |
| Projects | write | Adds an issue to the board and sets or clears its values there. |
| Issue fields | read | Reads the organization's issue fields, such as an issue's priority. |

Which account a token belongs to is read from GitHub's answer for the signed-in user, which needs no permission.

What only an organization owner may do never goes through the app: creating a project's repository, a host's deploy
key, granting or revoking a person's read access and changing members run with an owner's own administration token,
which that owner declares to Porelo.

## The risk of Workflows write

You want to know what Workflows write allows.

- **Why it is asked for:** GitHub refuses a push that changes a workflow file without it, so a task whose change
  edits a workflow could not hand its work back.
- **The risk:** a changed workflow runs on the task's branch, and there it can reach the repository's secrets.
- **What guards against it:** not this permission. Porelo's gate holds a task's work until you have read it, and
  your review decides before anything is merged. Read a change to `.github/workflows` with that in mind.

## How long a token lives

You want to know when you have to sign in again.

- **The app's tokens do not expire.** GitHub lets an app expire its user access tokens; this app is opted out, in
  its settings under Optional features, User-to-server token expiration ([GitHub: refreshing user access
  tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/refreshing-user-access-tokens)).
- **So you sign in once.** A token works until you revoke the app's authorization, as the next section shows.
- **After you revoked it**, `porelo credentials sign-in --id ID` signs you in again in place of the old credential.

## Removing the app

You want Porelo to stop acting for you at GitHub.

1. **Revoke your authorization:** on GitHub, open Settings, then Applications under Integrations, the tab
   Authorized GitHub Apps, and choose Revoke next to the app. Only you can do this; GitHub says it will "fully
   deactivate any tokens issued to the app on your behalf" ([GitHub: reviewing and revoking authorization of GitHub
   Apps](https://docs.github.com/en/apps/using-github-apps/reviewing-and-revoking-authorization-of-github-apps),
   [GitHub: reviewing and modifying installed GitHub
   Apps](https://docs.github.com/en/apps/using-github-apps/reviewing-and-modifying-installed-github-apps)).
2. **Uninstall it from an account:** Settings, Applications, the tab Installed GitHub Apps, Configure next to the
   app, then Uninstall. For an organization: Your organizations, Settings next to it, GitHub Apps under Third-party
   Access, Configure, then Uninstall. The app then loses access to that account's repositories only.
3. **Drop the credential's record on your machine:** `porelo credentials forget ID`, with the id
   `porelo credentials list` shows.
