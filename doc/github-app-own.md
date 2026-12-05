# Your own GitHub App for Porelo

Your organization would rather not trust Porelo's GitHub App, so it registers an app of its own with the same
settings, and Porelo signs its people in as that app.

- **It is yours alone**: it can be installed only on your organization, and you decide its name and its
  repositories.
- **It asks for exactly what Porelo's app asks for**, the permissions [Porelo's GitHub App](github-app.md) lists.
- **It holds nothing secret either**: no client secret, and no private key file kept anywhere.

For example, your organization `example-org` registers "Example Porelo", installs it on its repositories, and each
of its people enters its client id once in their Porelo settings; `porelo credentials sign-in` then asks GitHub for
a token of "Example Porelo".

## Registering the app

You are an owner of the organization and want to register the app.

1. Open `https://github.com/organizations/<your organization>/settings/apps/new`. It is also reached through the
   organization's Settings, then Developer settings, GitHub Apps and New GitHub App. Only an owner sees it.
2. Fill in the form:

   | Field | What to enter |
   |---|---|
   | GitHub App name | A name of your choice. Names are unique across GitHub, so "Porelo" and "Porelo Sign-In" are taken. |
   | Homepage URL | Any address of yours. |
   | Callback URL | None: delete the empty row. Leave redirects to any address off. |
   | Expire user authorization tokens | Off: uncheck it, it is checked at first. |
   | Request user authorization (OAuth) during installation | Off. |
   | Enable Device Flow | On. |
   | Setup URL | Empty. |
   | Webhook, Active | Off. |
   | Repository permissions | Actions read; Contents read and write; Issues read and write; Metadata read; Pull requests read and write; Workflows read and write. |
   | Organization permissions | Projects read and write; Issue fields read-only. |
   | Account permissions | None. |
   | Where can this GitHub App be installed? | Only on this account. |

3. Choose Create GitHub App. If GitHub refuses the form, for example because the name is reserved, it resets some
   fields on the form it shows again, among them where the app can be installed and token expiry: check every field
   once more before you choose Create again.
4. Check two settings of the new app. The app's page shows its **client id**; note it.
   - **Optional features, User-to-server token expiration:** it shows Opt-in when expiry is off. If it shows
     Opt-out, choose it.
   - **Advanced:** it shows Make public. Leave the app private: it is your organization's alone.
5. Generate a private key. GitHub requires one before the app can be installed ("You must generate a private key in
   order to install") and downloads it as a `.pem` file. Delete that file at once: Porelo never uses it, and GitHub
   keeps only its public half. GitHub does not let an app delete its last key, so the key stays listed on the app's
   page.
6. Make no client secret. Porelo does not use one.
7. Choose Install App, then your organization, and choose all repositories or the ones Porelo works in. The
   installation page names Contents as code, for example "Read and write access to code", so check the permissions
   there against the table above.

## Letting Porelo sign in as your app

Each person of your organization wants Porelo to use your app.

1. Add the client id to their account settings, `$XDG_CONFIG_HOME/porelo/config.yml`:

   ```yaml
   sign_in:
     clients:
       "https://github.com/": your-app-client-id
   ```

2. Sign in as usual: `porelo credentials sign-in --instance github@https://github.com/`. The code they confirm at
   github.com names your app.

A credential made with Porelo's app before stays one of Porelo's app. To change, revoke Porelo's app as
[Porelo's GitHub App](github-app.md#removing-the-app) shows, then sign in again with `--id ID`.

In detail: [account settings](core/configuration-details.md) and [a credential made by signing
in](core/credentials-details.md).
