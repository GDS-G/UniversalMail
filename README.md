# Universal Mail & Calendar

**Backend 0.6.0 · Single-owner development release**

[Upgrade and connect](docs/OPERATIONS.md) · [Local setup](docs/LOCAL_SETUP.md) · [Server setup](docs/SERVER_SETUP.md) · [Roadmap](docs/ROADMAP.md) · [Verification](docs/VERIFICATION.md)

The FastAPI service provides 26 shared actions over a scoped MCP connection and the authenticated owner API. The Windows launcher uses Docker Desktop. Local stdio and Streamable HTTP are tested against disposable accounts. A private ChatGPT connection, provider consent and live mailbox checks are separate steps.

This release adds native calendar consent, scheduling and RSVP, mailbox search, draft replies and forwards, individual MIME attachment downloads, inline images, folder actions, Graph reporting, selected cross-account imports and optional fixed-template reply rules. The [operator guide](docs/OPERATIONS.md) covers permissions, limits and recovery. Rules are disabled until the owner creates one.

**Existing installations** should preserve the original .env and Docker volume before upgrading. See the [upgrade steps](docs/OPERATIONS.md#upgrade-a-windows-installation). The earlier Windows and Gmail observations apply to 0.5.0 only. The recent Windows check found the local service offline. The personal Microsoft account still lacked directory access for app registration.

## Start here — local computer or your server

For Windows, install/start Docker Desktop in Linux-container mode, extract this
repository and run from its folder:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Start-UniversalMail.ps1 -CopyKey
```

The launcher checks compatibility, builds the app, generates keys without overwriting
existing ones, starts the local service, verifies health and opens `/setup`. No host
Python installation is needed. This command must run on **your PC**, not in ChatGPT's
sandbox. No mailbox is connected until you complete provider consent.

[Local setup](docs/LOCAL_SETUP.md) · [Server setup](docs/SERVER_SETUP.md)

The `/setup` page offers both deployment paths, exact callback URIs, one-time app
registration guidance, encrypted provider app-credential storage and mailbox sign-in.
The Linux server launcher configures Docker volumes and a Caddy HTTPS proxy on an
existing compatible host; it does not buy a server or change DNS/firewalls. Remote
SSH provisioning and automatic local-to-server data migration are not implemented.

## Local setup

1. Install Python 3.12 or 3.13 and run `python -m pip install -r requirements.txt`.
2. Copy `.env.example` to `.env` and generate a master key and an independent API key:

```sh
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

3. Store the generated values in `.env`; do not commit that file. Enter provider app credentials there, following [OAuth setup](docs/OAUTH.md).
4. Run:

```sh
python -m uvicorn universalmail.main:app --host 127.0.0.1 --port 8000 --env-file .env --no-access-log
```

5. Open `http://localhost:8000/connect`. Enter the **server API key**, not an email password. Check configuration, then choose a provider. The key is sent only to this server in an HTTP header and is not put in browser storage or a URL.
6. Inspect the authenticated API at `/docs`, using the `X-API-Key` header. `/health` reports server health, not provider connectivity.

For Docker, populate `.env`, then `docker compose up --build`. The service binds to localhost. The container runs as UID 10001; an existing data volume must be writable by that UID. Back up existing data before changing ownership or upgrading.

For remote use, configure a fixed HTTPS origin and disable insecure localhost mode. Suppress OAuth query strings in proxy logs. No hosting account, OAuth app registration, paid subscription, or deployment is created by this repository.

## API and compatibility notes

`POST /accounts/native` now returns **410**: manual refresh-token registration was removed. Use `/connect` and the authenticated `/oauth/{gmail|outlook}/start` flow. Existing encrypted accounts are retained; reconnect when requested. `/oauth/status` reports configuration without returning secrets.

Native folder/message listings now return `{ "items": [...], "next_page_token": ... }`. Pass the cursor back to the same resource until it is null. Outlook root folders are not the complete hierarchy: query each folder with children using `parent=<folder id>`. Legacy IMAP listings are bounded. Use /actions/search_mail for paginated inventory.

A sender filter does not change existing messages and does not mean a provider block list was inspected. Removing an account deletes local credentials; it does not revoke the provider's original consent. A successful send response means provider acceptance, not recipient delivery.

## Remaining acceptance work

The [roadmap](docs/ROADMAP.md) retains all open requirements. Outlook.com registration and live provider tests, private ChatGPT binding, custom OAuth, large file transfers, complete calendar and mailbox parity, robust background synchronization, migration fidelity, remote deployment and production hardening remain open. The Exchange PowerShell helper requires separate permissions. Graph Safe Senders is unavailable through this gateway.

## Tests

```sh
python -m pytest -q
python -m scripts.test_mcp_loopback
```

See [test scope](docs/TESTING.md), the [evidence ledger](docs/VERIFICATION.md), and
the [roadmap](docs/ROADMAP.md). The automated suite does not send mail, modify a
real inbox, or connect an actual provider account. Planned live acceptance checks
are listed separately and are not passing results until evidence is recorded.
