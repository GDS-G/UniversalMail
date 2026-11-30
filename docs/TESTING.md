# Test scope and acceptance checks

This document defines how to verify the requirements in
[ROADMAP.md](ROADMAP.md). Record actual results and their limits in
[VERIFICATION.md](VERIFICATION.md); a check listed here is a plan, not a passing
result. Provider support must be supported by evidence for that provider and
account type.

## Current evidence

Reviewed on **2026-11-30**. The audited source baseline is v0.5.0; the live local
UI also reported v0.5.0, but its exact deployed commit was not independently read.
This update records scoped live read-only checks without rerunning the automated
suite.

- **Historical mock-suite report:** `python -m pytest -q` recorded **103 passed**
  (68 earlier mail/OAuth regression tests and 35 setup/deployment tests). The
  earlier document also recorded Python source and setup JavaScript syntax
  checks passing. The run date and raw output were not retained here. See
  [E-MOCK-050-HIST](VERIFICATION.md#e-mock-050-hist).
- **User-observed local setup:** Windows local service availability and
  administration unlock succeeded in screenshots supplied in the private
  conversation. Evidence was recorded/reviewed on 2026-11-29; screenshot capture
  and observation dates were not supplied. See
  [E-WIN-LOCAL-001](VERIFICATION.md#e-win-local-001).
- **User-observed Gmail sign-in:** The local callback reported verified identity
  and saved tokens for one Gmail account. It explicitly said mail actions had
  not been tested. Evidence was recorded/reviewed on 2026-11-29; screenshot
  capture and observation dates were not supplied. See
  [E-GMAIL-OAUTH-001](VERIFICATION.md#e-gmail-oauth-001).
- **CI:** All four jobs in
  [run 43359841422](https://github.com/GDS-G/UniversalMail/actions/runs/43359841422)
  passed for the v0.5.0 source baseline. The run occurred on 2026-11-13 and was
  reviewed on 2026-11-29; it was not rerun that day. See
  [E-CI-050](VERIFICATION.md#e-ci-050) for exact commit, job IDs and limits. The
  job summaries do not independently establish the historical test-case count.
- **Scoped live Gmail reads:** On 2026-11-30, authenticated local Swagger checks
  returned HTTP 200 for account metadata, 28 Gmail labels (15 system labels), a
  one-item Inbox listing and its matching message payload. The label cursor was
  null; the Inbox result had another page available, which was not requested.
  The existing-message payload had 26 headers and plain-text/HTML MIME parts
  with body data; full body content was not manually decoded or rendered. This
  was not a seeded test fixture or complete inventory acceptance. See
  [E-GMAIL-READ-001](VERIFICATION.md#e-gmail-read-001), including the resolved
  credential-entry 401 and exact remaining boundaries.

Beyond that scoped read-only sample, complete mailbox inventories/pagination,
body rendering, delivery, attachments, mailbox writes, sender trust, reporting,
refresh/reconnection, revoked consent, Microsoft sign-in, calendars, migration,
remote deployment and ChatGPT MCP access remain unverified. The Microsoft app
was not configured on the inspected local instance. Some of these capabilities
are not implemented; consult the roadmap before trying them.

## Automated suite scope

Existing simulated coverage includes OAuth state/PKCE/replay and wrong-browser
rejection; token rotation/cache; Gmail filters and read-back checks; MIME/Bcc;
native pagination; targeted IMAP moves; partial SMTP acceptance; API auth; secret
redaction; setup-key generation and preservation; encrypted provider app
configuration; callback origin configuration; server hostname validation; and
loopback-only local port binding. Simulated provider responses do not demonstrate
behavior in a real mailbox.

The existing suite can be run in the configured development environment with:

```sh
python -m pytest -q
```

Record the date, exact revision, environment, command, result and failures for a
new run. Do not carry the historical count forward as a newly observed result.
For documentation-only edits, checking links and consistency is sufficient unless
there is a concrete reason to rerun runtime tests.

### Configured CI jobs

| Job | Configured coverage | Evidence boundary |
| --- | --- | --- |
| Python 3.12 / 3.13 | Compilation and pytest suite | Provider responses are simulated. |
| Windows launcher | PowerShell parsing and read-only preflight with a mocked Docker CLI | Does not install Docker or start a real Windows Docker engine. |
| Linux Docker | Build/start, local health/setup access, authentication checks | Does not establish Windows behavior or provider authorization. |
| Caddy validation in Docker job | Validate proxy configuration syntax | Does not test public DNS, certificate issuance or a reachable HTTPS deployment. |

For each future run, attach its GitHub Actions URL and exact commit before marking
any job passed. Record failures, skipped steps and relevant job-level limitations.

## Acceptance checks

Start with read-only checks on each newly connected account. Use controlled test
messages, files and calendars for subsequent writes and recipient-directed
actions that the user has authorized. Record provider-visible state and cleanup
results; an HTTP success response alone is insufficient for a mailbox change.
Do not infer delivery from provider submission acceptance.

| Stable check ID | Requirement and passing evidence | Current boundary |
| --- | --- | --- |
| T-LOCAL | Launch on the user's Windows computer; unlock setup; restart with the same persisted account/configuration; confirm local access and authentication. | Reachability/unlock user-observed. Clean installation, reboot/restart and persistence not verified. |
| T-OAUTH | Connect each supported native account type; verify expected identity; demonstrate refresh, restart persistence, revoked/expired consent handling and successful reconnection without retaining invalid credentials. | One Gmail sign-in user-observed. Microsoft, refresh, expiry, revocation and reconnection unverified. |
| T-INVENTORY | Enumerate inbox, sent, junk/spam, trash, archives, custom/nested/hidden folders and all pages that the provider exposes; compare counts and contents to its normal client. Read controlled plain-text, HTML and internationalized messages. | **Open.** [E-GMAIL-READ-001](VERIFICATION.md#e-gmail-read-001) verifies Gmail label retrieval, one Inbox listing item and its matching API payload only. No full pagination, normal-client comparison or controlled-message corpus. Outlook unverified; custom pagination, UIDVALIDITY and localized-folder handling incomplete. |
| T-SEND | Send a controlled message; confirm actual recipient receipt, correct From/To/Cc, Bcc privacy at every recipient, and expected Sent-folder visibility. Record partial recipient acceptance accurately without blind retries. | MIME/SMTP/native submission exists. Real delivery/Bcc unverified; custom SMTP does not create an IMAP sent copy. |
| T-FORMAT | Send and reply with tables, bold, italic, underline, links, numbered lists, bullets and nested lists/numbering. Inspect rendering in Gmail and Outlook, including quoted original context and supported formatting. Record client versions and differences. | HTML payload support exists. No rich-text composer; native reply/thread behavior incomplete; real rendering unverified. |
| T-ATTACH | Send several controlled files and download each at the destination; compare filename, MIME type, byte count and hash. Verify inline images, Unicode filenames, and clear handling of size limits. | Sending exists, limited to 25 files / 20 MiB decoded total in this version. Individual download exists for custom IMAP only; native download/inline-image support incomplete. |
| T-REPLY-DRAFT | Create/update/send a draft and reply/reply-all to a controlled thread; confirm intended recipients, quoted context, headers and thread placement in the normal provider client. | Native drafts and full reply operations absent; optional reply headers alone do not satisfy this check. |
| T-ORGANIZE | Mark read/unread, flag/star, move/archive/trash/restore and manage supported labels/categories/folders; verify durable mailbox-visible state and unrelated-message preservation. Record unsupported operations explicitly. | Partial read/flag/move code only; no complete provider context-menu or label/category management. |
| T-SENDER-TRUST | Separately verify current-message not-junk state and persistent sender trust. Inspect the saved provider rule/list, reconnect, and use a later controlled message to check the intended behavior. Check conflicts with block rules/filters and do not claim spam-training proof. | Gmail filter schema and read-back exist in code; live behavior unverified. Outlook/custom persistent trust absent. |
| T-REPORT | On an approved provider test item, invoke its actual spam/phishing reporting mechanism and confirm the provider acknowledged the report; distinguish reporting from a label or folder change. | Provider-specific reporting absent. Do not report an arbitrary benign or third-party message as a test. |
| T-CUSTOM | Connect each named generic-provider candidate and custom server using its supported authentication/TLS/ports; verify inventory, receive/read, sending, attachments and changes in its normal client. Exercise configured private/local endpoints separately. | Generic IMAP/SMTP foundation only. POP3 absent; broader configuration, auth and inventory incomplete. |
| T-CALENDAR | List calendars; create/update/cancel events; send and accept/decline invites; inspect both organizer/attendee state; propose times from all selected calendars with time zones, DST, conflicts, recurrence and availability handled. | Calendar adapters, scheduling and CalDAV absent. Mail OAuth success grants no calendar proof. |
| T-TRANSFER | Copy/import between distinct accounts without forwarding. Verify original headers, bodies, formatting, timestamps, message/attachment data and expected destination behavior. Test deduplication/retry and failure recovery; remove the source only after successful verification. | Raw export only; cross-account import/move and durable migration jobs absent. |
| T-MCP | In the installed ChatGPT plugin, authenticate to the chosen local/server instance, list scoped capabilities, read a controlled message and exercise an authorized tool action; verify rejected unauthorized calls and correct account isolation. | Local bridge and remote authenticated MCP endpoint absent. Backend sign-in does not complete this check. |
| T-AUTONOMY | Under explicit configured authorization, run a controlled incoming-message/reply workflow; verify scope, recipients, draft/send policy, audit trail, retry/deduplication, loop prevention, stop controls and treatment of email content as untrusted input. | No autonomous workflow, background receiver or processing engine. |
| T-SERVER | Provision/configure an authorized compatible server; confirm external HTTPS, authentication, persisted data, restart, backup/restore, and local-to-server migration/rollback without duplicate processing. | Linux Docker/Caddy launcher exists. Provisioning, automatic migration/rollback and real DNS/TLS checks unfinished or unverified. |
| T-RELEASE | Review dependency locking/scanning, request/rate limits, auditability, egress/DNS-rebinding defenses, consent revocation and tested recovery for the deployment being released. Resolve failures or explicitly narrow the release claim. | Production hardening and release evidence incomplete. |

## Provider and result recording

Apply these checks to the
[provider verification matrix](VERIFICATION.md#provider-verification-matrix).
A Gmail result does not verify Outlook.com or Microsoft 365. An IMAP fixture does
not establish Yahoo, iCloud, AOL, Fastmail, Zoho, Proton Bridge or a custom host.
Record the actual provider/account type and configuration without publishing
addresses, credentials or private mailbox content.

Use the [acceptance evidence template](VERIFICATION.md#adding-acceptance-evidence)
for each result. Link its stable evidence ID from the relevant roadmap row.
If a check is blocked by missing implementation, account access or a provider
limitation, record **BLOCKED** with its cause and next action; do not call it a
passed test or silently remove it from the original scope.

The release is complete only when the roadmap's agreed requirements have matching
acceptance evidence. Mock tests, screenshots of setup and a successful consent
callback each establish useful but separate milestones.
