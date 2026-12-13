# Browser OAuth setup (backend 0.6.0)

The owner connects accounts on `/connect`. Provider passwords are entered only on Microsoft/Google pages. Authorization codes are exchanged by the backend; tokens are encrypted in SQLite. Do not paste client secrets, account passwords, or tokens into ChatGPT, issues, commits, or URLs.

## Server configuration

Set `UNIVERSALMAIL_PUBLIC_URL` to the exact externally reachable HTTPS origin, with no path, query, credentials, or fragment. Callback addresses are derived from this fixed setting, not inbound Host/Forwarded headers. Local development can use `http://localhost:8000` only with `UNIVERSALMAIL_ALLOW_INSECURE_LOCALHOST=true`; open that same hostname in the browser.

Set a generated `UNIVERSALMAIL_MASTER_KEY` and an independently generated `UNIVERSALMAIL_API_KEY` of at least 32 characters. No default master key is provided. A key change requires a migration plan for already encrypted data.

## Google

Create a Google Cloud project, enable Gmail API, configure the consent screen/audience/test users as appropriate, and create an OAuth client of type **Web application**. Register the exact callback:

`<public-origin>/oauth/gmail/callback`

Place `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` on the server. The current mail adapter requests `https://www.googleapis.com/auth/gmail.modify` and `https://www.googleapis.com/auth/gmail.settings.basic`. It requests offline access and consent so a refresh token can be issued. Missing required scopes or missing offline access fail explicitly. Optional calendar consent adds https://www.googleapis.com/auth/calendar and requires the Calendar API.

Google verification, test-mode restrictions, and Workspace policies may affect availability or credential lifetime. Those requirements are not bypassed by this project.

## Microsoft

Register an Entra application for the intended audience. To support organizational and personal Outlook accounts with `MICROSOFT_TENANT=common`, select the corresponding multi-tenant plus personal-account audience. Configure a **Web** platform redirect, not SPA:

`<public-origin>/oauth/outlook/callback`

Set `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET` (the secret value), and `MICROSOFT_TENANT`. Delegated scopes are `User.Read`, `Mail.ReadWrite`, `Mail.Send`, and `offline_access`; full Microsoft Graph resource prefixes are used for the Graph permissions. Organizational policy may require administrator consent. Optional calendar consent adds Calendars.ReadWrite.

The mailbox identity comes from the provider profile API. This flow does not decode an unverified ID token or accept an email address as proof of ownership. Selecting an optional expected mailbox prevents connecting the wrong account accidentally.

## Flow behavior

- Only an authenticated owner can initiate sign-in. The public connection page exposes no account data.
- Each attempt has S256 PKCE and an encrypted transaction with hashed state/browser binding, ten-minute expiry, provider binding, and a one-use callback.
- The browser binding is an HttpOnly, SameSite=Lax cookie; it is Secure on HTTPS. No provider token is returned to the browser or stored in localStorage.
- Failed or declined sign-ins require restarting. Exact provider and callback configuration must still match when the callback arrives.
- Successful reconnects replace credentials for the same identity. Refresh-token rotation is persisted before using the new access token. SQLite serializes refresh operations across workers; a higher-volume deployment needs a different locking/storage design.
- Deletes remove local account credentials only; provider-side consent revocation remains manual/not implemented.
- There are no automatic retries of mail writes after ambiguous network failures.

Disable access logging of OAuth query strings in both the app server and reverse proxy. The included launch command/container disables Uvicorn access logs. Never log authorization codes, cookies, tokens, message bodies, or credential request bodies.

## Provider references checked for this implementation

- [Google web-server OAuth](https://developers.google.com/identity/protocols/oauth2/web-server)
- [Google OAuth Flow / PKCE implementation](https://googleapis.dev/python/google-auth-oauthlib/latest/_modules/google_auth_oauthlib/flow.html)
- [Microsoft authorization-code flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow)
- [Gmail filter actions](https://developers.google.com/workspace/gmail/api/guides/filter_settings)
- [Microsoft Graph sendMail MIME contract](https://learn.microsoft.com/en-us/graph/api/user-sendmail?view=graph-rest-1.0)

The protocol paths are implemented and mock-tested. One personal Gmail sign-in
reached the verified-identity/token-save callback in a user-provided observation;
the evidence was recorded/reviewed on 2026-11-29, and its observation date was not
supplied. On 2026-11-30, separate scoped Gmail label, Inbox-list and message-payload
reads succeeded through the local backend; see
[E-GMAIL-READ-001](VERIFICATION.md#e-gmail-read-001). Microsoft remains unconfigured
on that instance. Microsoft sign-in, controlled token-refresh/reconnection tests
and other mail operations remain unverified. See the original
[sign-in evidence](VERIFICATION.md#e-gmail-oauth-001) and
[master roadmap](ROADMAP.md). Provider consent does not connect the server to
the installed ChatGPT plugin; see the [MCP setup guide](OPERATIONS.md).

## Guided setup in backend 0.6.0

The launcher generates the backend keys before any provider credentials are needed.
Open `/setup`, unlock with the generated administration key, and follow the Google
and Microsoft panels. Enter app client credentials into that local/private page;
they are encrypted in `oauth-client-gmail.enc` or `oauth-client-outlook.enc` alongside
the account database. Saved encrypted app settings override environment fallbacks.
No restart is required. The setting save operation is not a claim that credentials
are valid; provider consent and callback identity verification establish that later.

Default local Web application redirect URIs:

```
http://localhost:8000/oauth/gmail/callback
http://localhost:8000/oauth/outlook/callback
```

Choose the Web platform for these registrations. They belong to a server-side app
running locally, not to an SPA, browser extension or Microsoft public-client app.
With a different port or hosted deployment use the **exact** URIs shown by `/setup`.
Microsoft registration requires access to an Entra tenant even when connecting a
personal Outlook.com account. To enable calendar actions, select the calendar option in /setup and reconnect that mailbox.

Registration references:
- https://developers.google.com/identity/protocols/oauth2/web-server
- https://learn.microsoft.com/en-us/graph/auth-register-app-v2
