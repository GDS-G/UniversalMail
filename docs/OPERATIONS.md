# UniversalMail 0.6.0 operator guide

This single-owner build exposes 26 actions through two MCP transports and the authenticated REST API. Run the backend on the intended host. No tunnel, provider account, grant or reply rule is created by installing the package.

## Upgrade a Windows installation

1. Stop the old service using its stop launcher. Preserve that installation's private .env, the Docker volume universalmail_universalmail_data, the encrypted app configuration, and a separate protected backup of the master key. Back up the volume while stopped. Do not run Compose down with the volumes option.
2. Update the existing source directory, keeping its original .env and project name. If moving to a new source folder, securely copy that same .env into it **before** launching. Starting a new key set against an existing volume can leave accounts unreadable.
3. Start Docker Desktop in Linux container mode. From the updated directory, run the launcher with the same port as before.

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Start-UniversalMail.ps1 -CopyKey
   ```

4. Check /health for version 0.6.0. Open /setup using the exact configured origin. Paste the key into the administration field and select **Check setup**. Verify the expected identities. A saved account can need renewed consent.
5. For optional calendars, enable Google Calendar API or add delegated Calendars.ReadWrite to the Microsoft registration. Select **Request calendar access** before reconnecting the intended account. Mail-only connections remain usable without this step.
6. Before rollback, stop reply rules and revoke grants. Stop the service, restore the matching previous source, .env and stopped-volume backup together, then verify identities again. No automatic downgrade, backup or server migration runs.

## Local MCP

On /setup, choose the intended mailboxes. Start with mail.read only and a short expiry. Select local stdio, then **Authorize selected access**. There is one local grant per installation. Authorizing another replaces it. Only use this mode with an owner-controlled Docker host and a private client. Any principal with access to this Docker daemon is trusted.

The client command from the project directory is

```sh
docker compose -p universalmail exec -T universalmail python -m universalmail.stdio
```

When the host client starts elsewhere, use an absolute project directory with Docker Compose's --project-directory option. A compatible local client configuration in the project directory is

```json
{
  "mcpServers": {
    "universalmail": {
      "command": "docker",
      "args": ["compose", "-p", "universalmail", "exec", "-T", "universalmail", "python", "-m", "universalmail.stdio"]
    }
  }
}
```

An eligible private [Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) may use this stdio command on the Docker host. Configure the tunnel and its audience separately. Anyone who can use that tunnel can use its local grant. Never share an owner-only tunnel. No hosted connection was tested or automatically selected.

For a client that supports Streamable HTTP bearer headers, choose HTTP in setup. Copy the one-time displayed token to the client secret store, clear the setup page and use the exact endpoint displayed. The administration key is rejected as an MCP credential. Each HTTP request checks expiry and revocation. Use **List active grants** and **Revoke** to stop further requests. A request in progress can finish.

For an external OAuth authorization server on a fixed HTTPS deployment, set UM_ISSUER, UM_OWNER_SUB, UM_ACCOUNT_IDS (comma-separated local IDs), UM_SCOPES (space-separated maximum permissions) and UM_PUBLIC_KEY (pinned RSA public PEM with literal backslash-n line breaks). Configure the issuer to support the intended client's authorization code flow with PKCE, authenticate the owner and issue short-lived RS256 access tokens with iss, sub, iat, exp, scope and aud equal to the full configured origin plus /mcp. Configure client registration and callbacks with that issuer separately. Discovery uses /.well-known/oauth-protected-resource/mcp. Rotate the pinned key and restart on issuer key rotation. External token revocation is bounded by expiry or server configuration changes. No self-service OAuth issuer, client registration server, key discovery or multi-user support is included. Expose only the needed MCP and discovery paths to remote clients. Protect the owner API separately.

## Check the integration

Start with list_accounts, list_folders, search_mail and read_mail. Follow cursors with the same inputs and fetch Outlook children. IMAP IDs combine folder UIDVALIDITY and UID. Pass the same folder on subsequent calls. POP3 uses pop3_inbox and UIDL with read_mail. The owner REST equivalents are POST /actions/{action_name} with a JSON object and X-API-Key. /docs lists the schemas. Treat content, attachments and event descriptions as untrusted.

| Permission | Available actions and boundaries |
| --- | --- |
| mail.read | Required for all grants. Account and folder lists, search, message and attachment reads, draft inspection and POP3 inventory. Decode each base64 attachment chunk separately, concatenate and compare SHA-256. |
| mail.write | change_mail, manage_folder, file_mail, save_draft, prepare_reply, prepare_forward, report_message, trust_sender, copy_original and trash_verified_source. Deleting a folder can remove its contents. Provider writes can have partial effects. |
| mail.send | send_mail and send_draft. Inspect the draft and supply its current revision. Provider-side edits can race submission. Acceptance does not prove recipient delivery. |
| calendar.read | list_calendars, calendar_view, suggest_times and caldav_view. Suggestions consider the selected native calendars only. Tentative Graph events block time. Use offset-aware timestamps and an IANA working zone. |
| calendar.write | save_event, respond_invitation and cancel_event. Attendees may be notified. Verify the intended occurrence and organizer. Event writes cover timed events. Series editing, reminders, all-day creation and attendee delivery verification remain incomplete. |

Use the owner API to add /accounts/custom, /accounts/pop3 or /accounts/caldav. POP3 is read-only with verified TLS and UIDL. CalDAV requires a fixed HTTPS collection URL and returns selected event fields without recurrence expansion. IMAP and SMTP support implicit TLS or STARTTLS on explicit ports, optionally with a separate pair of SMTP credentials. Custom OAuth, autodiscovery, Sent append and reliable provider-specific presets are outstanding. Keep private host access disabled unless needed and enforce network egress restrictions separately.

## Message handling

Gmail search uses provider syntax. Graph search uses KQL and may cap results. IMAP TEXT search currently requires ASCII. Use read_mail for decoded content and attachment hashes. Native reads use original MIME, with a 32 MiB parsing limit. Provider limits, SDK HTTP request size, client limits and tunnel limits can be smaller than the 20 MiB combined decoded composer limit. Inline PNG, JPEG, GIF and WebP files require a matching HTML cid reference. HTML is sanitized. Include a plain alternative. For Gmail replies opt into quote_history for original text and available inline images. Graph creates a native reply. Graph draft edits retain existing files. Verify recipients, quoted material and attachments before submission.

report_message calls [Graph reportMessage](https://learn.microsoft.com/en-us/graph/api/message-reportmessage?view=graph-rest-1.0). Use it only for an explicitly authorized report. file_mail changes filing or labels. trust_sender verifies a Gmail filter. The separate Set-UniversalMailSender.ps1 helper needs an existing authorized Exchange PowerShell session with [mailbox junk configuration](https://learn.microsoft.com/en-us/powershell/module/exchange/set-mailboxjunkemailconfiguration) permissions. Use -Mailbox, -Sender and -Action Trust, Untrust, Block or Unblock. Start with -WhatIf. It reads the list back and never removes conflicting entries automatically. It is separate from Graph and cannot be assumed to work on personal Outlook.com.

copy_original accepts Gmail, Outlook and IMAP sources with Gmail or UIDPLUS IMAP destinations. It records a durable attempt before the provider request. Repeat exactly the same job to recheck a known destination. An UNKNOWN outcome needs manual reconciliation, never a blind re-import. BYTE_MATCH covers raw bytes and the selected target folder check. Provider dates, labels and flags may differ. Review metadata and the destination in the normal mail client. Only after explicit authorization for that consequence can trash_verified_source move a Gmail source into Trash for a Gmail destination. That action requires another byte and destination check. It never permanently purges. Do not use it when metadata differences are unacceptable.

## Optional reply rules

No rule exists by default. The owner API, separate from MCP, exposes POST and GET /automation/rules, DELETE /automation/rules/{rule_id} and GET /automation/activity. The general shared-action write log is at GET /activity. Rule bodies are encrypted at rest. Start with a controlled draft-only fixture.

```json
{
  "account_id": "replace-with-verified-account-id",
  "sender": "controlled-fixture@example.com",
  "exact_subject": "Scheduling test",
  "response": "I received your scheduling request.",
  "mode": "draft",
  "hours": 1
}
```

An active rule permits one fixed recipient, exact subject and literal reply. Send mode additionally requires authorize_fixed_recipient_send set to true. Configure only an approved response suitable for that address even if an incoming sender header is forged. No untrusted content can set the destination or template. The worker checks a bounded 25-item native Inbox page every minute while the backend runs. It can miss messages and is unsuitable as a guaranteed delivery queue. One rule per account, maximum seven days, at most one reservation per rule per 24 hours. Headers indicating loops, list mail or a different reply address prevent submission. An uncertain submission pauses the rule. Inspect activity and the provider before recovery. Stopping a rule cannot cancel an in-flight request. Revoke rules independently of MCP grants.
