# Verification evidence ledger

This ledger records what has actually been observed and the limits of each result.
[ROADMAP.md](ROADMAP.md) owns the project requirements and completion status;
[TESTING.md](TESTING.md) owns the acceptance checks. A roadmap item is complete
only when evidence covers its acceptance criteria for the claimed providers and
deployment modes.

Previous review: **2026-11-30**. Audited source baseline: **v0.5.0**, commit
[`9247f0701bd6484f8e2744e7b023c0e50d6d372a`](https://github.com/GDS-G/UniversalMail/tree/9247f0701bd6484f8e2744e7b023c0e50d6d372a).
This ledger records scoped live read-only Gmail checks and a Microsoft app-setup
prerequisite block. That review did not rerun the automated suite. The observed local application
reported v0.5.0; its exact deployed commit was not independently read.

## Evidence levels

| Level | What it establishes | What it does not establish |
| --- | --- | --- |
| **IMPLEMENTED / CODE-REVIEWED** | A specific code path exists in the cited revision. | That the provider accepts it, the user can reach it through ChatGPT, or the result appears correctly in the mailbox. |
| **MOCK-TESTED** | Automated tests passed against simulated provider responses or local fixtures in the recorded environment. | Real OAuth consent, provider behavior, message delivery, or external client rendering. A historical report is identified as historical. |
| **CI-VERIFIED** | A reviewed CI run and its jobs passed for an exact revision. Record whether each job uses mocks or actual local services. | Untested live providers, deployment environments, or client behavior. |
| **USER-OBSERVED** | A user-provided observation or screenshot demonstrates the explicitly described behavior. | Unseen actions, independent reproduction, or operation of other features. |
| **LIVE-TESTED** | A controlled test against a real provider or deployment records the procedure, expected result, observed result, and supporting evidence. | Support for other providers, account types, versions, or scenarios that were not tested. |
| **UNVERIFIED** | Evidence is missing, incomplete, or not reviewed. | Success or failure. Use a separate outcome of FAIL, BLOCKED, or INCONCLUSIVE when one was actually observed. |

Implementation and verification are separate: an implemented feature can remain
unverified. A successful login does not complete a mail test. A healthy container
does not establish ChatGPT connectivity. A message moved out of spam does not
establish persistent sender trust.

## Evidence index

| Stable ID | Evidence and outcome | Scope |
| --- | --- | --- |
| [E-BUILD-060](#e-build-060) | Local test results for 0.6.0 | Python suite and isolated MCP clients |
| [E-CI-060](#e-ci-060) | CI-VERIFIED scoped pass | Linux Docker, Windows preflight, Python 3.12 and 3.13 |
| [E-LOCAL-002](#e-local-002) | Live access BLOCKED | Windows service offline and Microsoft directory unavailable |
| [E-CODE-050](#e-code-050) | CODE-REVIEWED, 2026-11-29 | v0.5.0 implementation and explicit missing capabilities. |
| [E-MOCK-050-HIST](#e-mock-050-hist) | Historical MOCK-TESTED report: 103 passed | Earlier local simulated suite; original run date and raw output not recorded here. Not rerun on 2026-11-29. |
| [E-WIN-LOCAL-001](#e-win-local-001) | USER-OBSERVED success; recorded/reviewed 2026-11-29 | Windows local setup reachable and administration unlock successful; observation date not supplied. |
| [E-GMAIL-OAUTH-001](#e-gmail-oauth-001) | USER-OBSERVED success; recorded/reviewed 2026-11-29 | One Gmail identity verified and token-save success reported by the local callback; observation date not supplied. |
| [E-CI-050](#e-ci-050) | CI-VERIFIED success; run 2026-11-13, reviewed 2026-11-29 | All four jobs passed at the source baseline; mocked mail/OAuth checks and scoped launcher/container checks. No rerun today. |
| [E-GMAIL-READ-001](#e-gmail-read-001) | LIVE-TESTED scoped PASS, 2026-11-30 | Authenticated account listing, Gmail label inventory, one Inbox listing item and its matching message API payload. Full T-INVENTORY acceptance remains open. |
| [E-MICROSOFT-SETUP-001](#e-microsoft-setup-001) | LIVE-TESTED prerequisite check: BLOCKED, 2026-11-30 | Microsoft app remains unconfigured; the observed personal-account session could not access a manageable directory for app registration. No mailbox consent or Outlook API test occurred. |

### E-BUILD-060

Recorded 2026-12-12 America/Chicago. Backend 0.6.0 on Linux, Python 3.12.16,
clean virtual environment, MCP SDK 1.30.0. Source fingerprint of the tested
runtime, launchers, scripts and tests at this revision is
`928e16e306215361ea5f5df7f022f6b90d8911c56d52ad5ac9d7023138363794`.
Reproduce on a Linux checkout with LF endings using

```sh
git ls-files -z universalmail tests scripts requirements.txt Dockerfile '*yaml' '*.sh' '*.ps1' | sort -z | xargs -0 sha256sum | sha256sum
```

- **MOCK-TESTED, scoped pass.** The assistant ran python -m pytest -q against disposable databases. All 138 tests passed, with one Starlette TestClient deprecation warning. pip check, Python compilation, setup script syntax and shell syntax were checked separately. The original 103 tests also passed before changes.
- **Local client tests.** A real stdio child process accepted its grant and refused access before grant and after revocation. The first standalone loopback harness failed before connecting because the environment proxy required an unavailable SOCKS dependency. The test client now ignores proxies for its isolated loopback target. Running python -m scripts.test_mcp_loopback launched Uvicorn, negotiated Streamable HTTP with an SDK client, discovered 26 tools, isolated fixture accounts and rejected a revoked grant. No live ChatGPT session was involved.
- **Simulated cases.** Optional scope requests, unauthorized access, cross-account calendar denial, Graph reports, MIME/CID, draft revision checks, Gmail threading, IMAP UIDVALIDITY, POP3 TLS ordering, CalDAV parsing, calendar actions, DST conflict suggestions, duplicate or changed imports, and rule recipient/loop/unknown-outcome checks. See [tests](../tests) for exact assertions. The worker was exercised directly with simulated providers. No real rule was enabled.
- **Limits.** No Windows PowerShell, Docker or external OAuth authorization server was exercised by this local Python run. Exchange helper, server, tunnel and all live provider operations remain unverified. Source review and selected mocks do not establish all functions in any linked roadmap row. Follow [acceptance checks](TESTING.md) on the target installation. No live mailbox mutations or messages were authorized or attempted.

### E-CI-060

On 2026-12-12 America/Chicago the assistant reviewed the job and step results
for [Actions run 49057718090](https://github.com/GDS-G/UniversalMail/actions/runs/49057718090)
at [a2185e6](https://github.com/GDS-G/UniversalMail/commit/a2185e631e8a5141b3e2c6387c34a58790e7367b).
All four jobs succeeded. Python 3.12 (150901739858) and 3.13 (150901739974)
compiled and ran the suite. Windows (150901739771) passed PowerShell parsing,
mocked Docker preflight and mock Exchange list checks. Linux Docker
(150901739590) built and launched the backend, verified health and owner access,
validated the Caddy configuration and stopped the disposable containers.
No real Windows deployment, live Exchange session, TLS issuance or ChatGPT
connection was exercised. The local count in E-BUILD-060 is separately observed.

### E-LOCAL-002

Direct private Chrome observations, 2026-12-12 America/Chicago. The existing
Windows localhost setup URL refused the connection twice. Runtime version and
stored identities could not be inspected. The personal Microsoft session was
rejected for the Entra tenant. No work directory was selected, no registration
was created and no permissions were changed. T-LOCAL, T-OAUTH and T-MCP remain
blocked on the intended deployment. Restore the original local configuration,
start Docker and provide an authorized app-registration directory for the
Microsoft path. Earlier scoped evidence remains historical.

### E-CODE-050

- **Reviewed:** 2026-11-29, read-only inspection of the v0.5.0 source baseline
  and matching release archive.
- **Sources:** [main.py](../universalmail/main.py),
  [native_providers.py](../universalmail/native_providers.py),
  [mime.py](../universalmail/mime.py),
  [imap_smtp.py](../universalmail/imap_smtp.py),
  [setup_page.py](../universalmail/setup_page.py), and
  [server setup instructions](SERVER_SETUP.md).
- **Established:** Gmail and Microsoft Graph mail adapters exist; HTML MIME and
  multiple-attachment sending exist; custom IMAP/SMTP has basic mail operations
  and individual attachment downloads. Gmail has a separate persistent
  never-mark-as-spam filter operation with read-back verification in code.
- **Boundaries:** Native Gmail/Outlook individual attachment-download routes,
  complete native replies/drafts, general label/category management, Outlook Safe
  Senders, provider-specific reporting, POP3, calendar adapters, CalDAV,
  cross-provider import/move, MCP connectivity and autonomous processing remain
  absent or incomplete. The setup UI is not an email composer. The custom SMTP
  path does not append a sent copy to an IMAP Sent folder. Mail retrieval is
  on-demand; no background synchronization or push receiver is implemented.
- **Not established:** Any real-provider mail operation, delivery, formatting,
  attachment integrity or persistent sender-filter behavior.

### E-MOCK-050-HIST

- **Provenance:** The existing
  [v0.5.0 testing document at the source baseline](https://github.com/GDS-G/UniversalMail/blob/9247f0701bd6484f8e2744e7b023c0e50d6d372a/docs/TESTING.md)
  recorded `python -m pytest -q` with **103 passed**: 68 earlier mail/OAuth
  regression tests and 35 setup/deployment tests. It also recorded Python and
  setup JavaScript syntax checks passing.
- **Run date / environment / raw output:** Not retained in that document. The
  result is a historical report, not an independently rerun result for this
  documentation change.
- **Scope:** Simulated provider responses and local fixtures covering OAuth,
  MIME/Bcc, Gmail filter schemas/read-back checks, pagination, IMAP moves,
  partial SMTP acceptance, API authentication, setup and configuration.
- **Not established:** Live mail, provider account connections, Google/Microsoft
  consent, successful Windows Docker installation, actual remote deployment,
  or ChatGPT MCP connectivity.

### E-WIN-LOCAL-001

- **Recorded / reviewed:** 2026-11-29.
- **Provenance:** User-provided screenshots in the private project conversation.
  Screenshot capture and observation dates were not supplied. Screenshots and
  user identifiers are not copied here.
- **Environment reported:** User's Windows computer, local v0.5.0 Docker setup.
- **Observed:** The local `/setup` page was reachable. The administration key
  successfully unlocked setup and the page reported the server reachable.
- **Established:** Local service availability and authenticated setup access at
  the time of the observation.
- **Not established:** Independent reproduction of a clean installation,
  reboot/restart persistence, long-running availability, remote access, mailbox
  operations, or ChatGPT access to this local server.

### E-GMAIL-OAUTH-001

- **Recorded / reviewed:** 2026-11-29.
- **Provenance:** User-provided callback screenshot in the same private
  conversation. Screenshot capture and observation dates were not supplied.
  The mailbox address, app identifiers, tokens, secrets and screenshot are
  deliberately excluded from the repository.
- **Environment reported:** The local v0.5.0 service and one personal Gmail
  account.
- **Observed:** The callback reported the account connected, its identity
  verified and tokens saved on this server. It also explicitly reported that
  mail actions had not been tested.
- **Established:** A real Google authorization flow reached the application's
  successful identity and token-persistence callback.
- **Not established:** Mail listing/reading, sending/delivery, attachment
  handling, formatting, labels, sender filters, token refresh, expired/revoked
  consent handling, reconnect/restart persistence, calendars, or MCP access.
- **Result:** USER-OBSERVED success limited to this sign-in flow. No provider
  failure, successful refresh or successful reconnection is inferred.

### E-CI-050

- **Provenance / reviewed:** GitHub Actions run and job metadata checked through
  the GitHub connector on **2026-11-29**. The workflow was not rerun that day.
- **Run:** [43359841422](https://github.com/GDS-G/UniversalMail/actions/runs/43359841422),
  push event, created **2026-11-13T03:34:13Z**, completed with conclusion
  **success** at commit `9247f0701bd6484f8e2744e7b023c0e50d6d372a`.
- **Job results:** All four jobs completed successfully:

| Job | Job ID | Reviewed successful steps and scope |
| --- | --- | --- |
| `windows-launcher` | `131670458867` | PowerShell parsing and read-only preflight using a mocked Docker CLI. |
| `test (3.12)` | `131670458999` | Python compilation and pytest. Provider responses are simulated. |
| `test (3.13)` | `131670459228` | Python compilation and pytest. Provider responses are simulated. |
| `docker-local` | `131670459044` | Actual Linux Docker launch; setup/authentication checks; Caddy configuration validation without certificate issuance; cleanup. |

- **Limits:** The reviewed job summaries do not establish a test-case count; the
  **103 passed** count remains the separate historical report E-MOCK-050-HIST.
  Mocked Windows preflight is not a Windows Docker installation test; the user's
  observed startup is separate evidence E-WIN-LOCAL-001. Caddy validation is not
  DNS or certificate issuance. These jobs do not authorize a provider account,
  exercise a live mailbox or verify ChatGPT connectivity. Their success applies
  to the cited revision, not automatically to future revisions.

### E-GMAIL-READ-001

- **Result / recorded date:** LIVE-TESTED **PASS, scoped**, 2026-11-30. This is
  progress on MAIL-01, MAIL-03, MAIL-05, COMP-01 and G1; none of their full
  provider-wide acceptance criteria or the complete T-INVENTORY check is closed.
- **Test window:** 2026-11-30, approximately 16:27–16:31 UTC
  (10:27–10:31 America/Chicago). The first successful account response carried
  HTTP date `2026-11-30T16:27:23Z`; browser checks were complete by 16:31 UTC.
- **Environment / version:** User's local Windows Docker instance, accessed
  through its Swagger API documentation in the connected browser. The UI
  reported backend **0.5.0**. The exact deployed commit was not independently
  read; the source baseline above is not an attestation of the running image.
- **Observer / authorization:** Assistant-operated browser checks under the
  user's authorization for read-only verification, after the user supplied the
  real administration key directly in the local request-header field. The
  sample was an existing Inbox message, not a seeded or controlled test fixture.
- **Preconditions observed:** Setup was unlocked; Google app configuration was
  present; Microsoft app configuration was absent; one personal Gmail account
  was stored. No Microsoft sign-in was attempted.
- **Expected result:** Authenticated account metadata and Gmail labels would
  load, a bounded Inbox listing would return one available message, and its
  detail request would return the same message's API payload.

| Read-only check | Observed result |
| --- | --- |
| `GET /accounts` | HTTP 200; one stored personal Gmail account. |
| Native Gmail folders/labels | HTTP 200; 28 labels, including 15 system labels. System names included `INBOX`, `SENT`, `SPAM`, `TRASH` and `DRAFT`; `next_page_token` was null. |
| Native Gmail messages, folder `INBOX`, limit 1 | HTTP 200; one item and a next-page token. Further pages were not requested. |
| Detail request for the listed message | HTTP 200; returned ID matched the listed item. Payload was `multipart/alternative`, with 26 headers and `text/plain` and `text/html` parts containing body data. |

- **Pass scope:** Live authenticated access through this local backend to this
  account's label inventory, a single Inbox listing result and its matching
  structured message response. Full body content was not manually decoded or
  rendered; presence of MIME body data does not verify rendering or fidelity.
- **Troubleshooting retained:** An earlier request returned HTTP 401 after a
  masked setup-field value was copied as the request key. The user entered the
  real key locally, and the subsequent checks above returned HTTP 200. This was
  resolved credential-entry troubleshooting, not a controlled negative-auth
  test, a provider failure or evidence of token refresh.
- **Not established:** Complete inventory comparison with the normal Gmail
  client, message access in all special/custom labels, exhaustive pagination,
  a controlled message corpus, unread-state preservation, original-message
  export, attachment download/integrity, formatting, delivery, any mailbox write,
  sender trust/reporting, background receiving, refresh/revocation/reconnection,
  Outlook or custom providers, calendars, migration, MCP or autonomous replies.
  Browser operation of Swagger does not implement a UniversalMail MCP bridge.
- **Cleanup / evidence handling:** No mailbox writes or sends were performed.
  The API test tab was closed and the temporary copied-key variable cleared;
  the setup page was left for review. Evidence is the assistant's direct private
  browser observation, summarized here without credentials, mailbox addresses,
  IDs, cursor values, custom-label names, message content or raw screenshots.
- **Related / next work:** Supplements E-GMAIL-OAUTH-001 without changing that
  earlier observation's scope. Continue the remaining T-INVENTORY comparisons,
  pagination and controlled-message checks; authorize any send or state-change
  checks separately. Microsoft configuration and sign-in remain outstanding.

### E-MICROSOFT-SETUP-001

- **Result / observation date:** LIVE-TESTED **BLOCKED**, 2026-11-30, limited to
  the Microsoft app-registration prerequisite. DEP-05, AUTH-04, AUTH-05,
  COMP-01, G1 and T-OAUTH remain open; no Outlook connection is established.
- **Observer / environment:** Assistant-operated connected browser during
  authorized Microsoft setup. The local UniversalMail instance reported
  Microsoft app configuration absent. Its UI reported backend 0.5.0; the exact
  deployed commit was not independently read.
- **Expected result:** Reach an authorized, manageable Microsoft Entra directory
  in which the owner can register and configure the UniversalMail application.
- **Observed:** An existing personal Microsoft account session was selected. Entra then
  displayed `AADSTS16000`, indicating the account was not present in the
  selected directory. In that personal-account session, **Manage tenants**
  showed zero results / **No tenants found**, with **Create** disabled.
- **Block scope:** A suitable app-registration directory was not accessible in
  the observed session. This does not establish whether the owner can access
  another authorized directory or complete a separate tenant-onboarding path.
  The portal sign-in is separate from UniversalMail mailbox authorization.
- **Actions / limits:** No directory configuration was changed; no application,
  client secret or Graph permission configuration was created. No UniversalMail
  Microsoft mailbox consent flow or Outlook live API request was performed.
  Microsoft remains disconnected, and both personal and organizational mailbox
  support remain unverified. This is not a controlled test of the backend's
  OAuth failure handling.
- **Evidence handling:** Direct private browser observations, summarized without
  mailbox addresses, organization names, tenant/account/app identifiers,
  trace/correlation identifiers, credentials or raw screenshots.
- **Next action / owner:** The owner must identify an existing authorized,
  manageable Entra directory or complete suitable Microsoft/Azure account
  onboarding that provides one. Once access and app-registration permission are
  established, resume app registration, local configuration, mailbox consent and
  read-only Outlook checks.
- **Prerequisite reference:** [Microsoft Entra tenant setup](https://learn.microsoft.com/en-us/entra/identity-platform/quickstart-create-new-tenant),
  reviewed on 2026-11-30, confirms that app registration requires an accessible
  tenant, including for personal Microsoft accounts.

## Provider verification matrix

These rows are compatibility targets, not a claim that every named provider is
supported. A generic IMAP/SMTP path is only a candidate until that provider's
current authentication, server configuration and actual behavior are checked.
Each passing test must identify the provider and account type it covered.

| Provider / account type | Current route or candidate | Connection evidence | Real mail operations | Calendar / sender-trust boundary |
| --- | --- | --- | --- | --- |
| Gmail, personal | Native Gmail API | USER-OBSERVED OAuth success: E-GMAIL-OAUTH-001 | Scoped LIVE-TESTED read-only PASS: [E-GMAIL-READ-001](#e-gmail-read-001). Label inventory, one Inbox item and matching message API payload only; full acceptance and writes unverified. | Calendar opt-in unverified. Persistent never-spam filter implemented; live behavior unverified. |
| Outlook.com, personal | Native Microsoft Graph | App-registration prerequisite BLOCKED: [E-MICROSOFT-SETUP-001](#e-microsoft-setup-001); mailbox consent unverified | UNVERIFIED | Calendar opt-in unverified. No Graph Safe Senders path. |
| Microsoft 365, organizational | Native Microsoft Graph | Shared app configuration remains blocked: [E-MICROSOFT-SETUP-001](#e-microsoft-setup-001); organizational consent not attempted | UNVERIFIED | Calendar opt-in and separate Exchange helper unverified. |
| Yahoo Mail | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| iCloud Mail | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| AOL Mail | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| Fastmail | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| Zoho Mail | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| GMX Mail | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| mail.com | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| Proton Mail through Bridge | Local Bridge-to-IMAP/SMTP candidate; Bridge and network/TLS reachability are separate prerequisites | UNVERIFIED | UNVERIFIED | No direct Proton adapter; Bridge compatibility is unproven. |
| Custom IMAP/SMTP server | Generic TLS IMAP/SMTP implementation | UNVERIFIED on a real custom server | UNVERIFIED; inventory and configuration remain incomplete | No generic persistent trust/reporting operation or calendar adapter. |
| Custom POP3 server | Read-only TLS and UIDL | UNVERIFIED | UNVERIFIED | No POP3-based folder or calendar capability is claimed. |
| Custom CalDAV calendar | Read-only CalDAV REPORT | UNVERIFIED | Not a mail transport | Read-only unexpanded event fields. Live checks open. |

No controlled live tests of failure handling, refresh, revocation or reconnection
are recorded yet. Manual troubleshooting during setup does not verify those
negative paths. Neither the absence of a failure nor a successful sign-in changes
an unverified cell to passed.

The Microsoft app was not configured on the local instance observed in
E-GMAIL-READ-001 and remains unconfigured after E-MICROSOFT-SETUP-001. Both
Microsoft account types remain disconnected and unverified; the next prerequisite
is authorized directory access for app registration.

## Adding acceptance evidence

Use a new stable evidence ID for each result. Keep failed, blocked and inconclusive
results; add a linked retest rather than overwriting them. Link the relevant
roadmap requirement and acceptance check. A later failure can reopen a previously
verified requirement without denying that its code exists.

```text
Evidence ID: E-<PROVIDER-OR-ENVIRONMENT>-<FEATURE>-<NNN>
Recorded at: YYYY-MM-DDTHH:MM:SSZ
Observation or test date: <actual date, or not supplied>
Evidence level: CODE-REVIEWED | MOCK-TESTED | CI-VERIFIED | USER-OBSERVED | LIVE-TESTED
Outcome: PASS | FAIL | BLOCKED | INCONCLUSIVE
Roadmap requirement(s): <stable roadmap IDs / links>
Acceptance check(s): <TESTING.md check IDs>
Version / exact commit:
Provider and account type (no mailbox address):
Environment / client versions / deployment mode:
Observer and provenance: <role, run URL, or private user observation>
Authorization / controlled fixture: <what test action was authorized>
Preconditions and relevant configuration (no secrets):
Procedure:
Expected outcome:
Observed outcome:
Evidence: <sanitized run/artifact link, attachment hashes, or private provenance>
Pass scope: <exact criteria, providers and clients established by this result>
Limitations / untested cases:
Cleanup / rollback result, when relevant:
Related failure, retest or superseding evidence IDs:
Next action and owner:
```

Publish only the minimum redacted evidence needed to support the conclusion.
Do not commit mailbox addresses, message content, recipient lists, app client
identifiers, secrets, authorization codes, tokens, `.env` files or unredacted
screenshots/logs. Private observations can be described by date, provenance and
limited outcome as above. Record attachment hashes only for controlled test files.

When a result changes, update the evidence, its provider-matrix cell and the
linked roadmap row together. Leave unrelated cells and requirements unchanged.
