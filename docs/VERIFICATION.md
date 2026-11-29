# Verification evidence ledger

This ledger records what has actually been observed and the limits of each result.
[ROADMAP.md](ROADMAP.md) owns the project requirements and completion status;
[TESTING.md](TESTING.md) owns the acceptance checks. A roadmap item is complete
only when evidence covers its acceptance criteria for the claimed providers and
deployment modes.

Last reviewed: **2026-11-29**. Source baseline: **v0.5.0**, commit
[`9247f0701bd6484f8e2744e7b023c0e50d6d372a`](https://github.com/GDS-G/UniversalMail/tree/9247f0701bd6484f8e2744e7b023c0e50d6d372a).
This documentation update does not add a provider feature or run a new test suite.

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
| [E-CODE-050](#e-code-050) | CODE-REVIEWED, 2026-11-29 | v0.5.0 implementation and explicit missing capabilities. |
| [E-MOCK-050-HIST](#e-mock-050-hist) | Historical MOCK-TESTED report: 103 passed | Earlier local simulated suite; original run date and raw output not recorded here. Not rerun on 2026-11-29. |
| [E-WIN-LOCAL-001](#e-win-local-001) | USER-OBSERVED success; recorded/reviewed 2026-11-29 | Windows local setup reachable and administration unlock successful; observation date not supplied. |
| [E-GMAIL-OAUTH-001](#e-gmail-oauth-001) | USER-OBSERVED success; recorded/reviewed 2026-11-29 | One Gmail identity verified and token-save success reported by the local callback; observation date not supplied. |
| [E-CI-050](#e-ci-050) | CI-VERIFIED success; run 2026-11-13, reviewed 2026-11-29 | All four jobs passed at the source baseline; mocked mail/OAuth checks and scoped launcher/container checks. No rerun today. |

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

## Provider verification matrix

These rows are compatibility targets, not a claim that every named provider is
supported. A generic IMAP/SMTP path is only a candidate until that provider's
current authentication, server configuration and actual behavior are checked.
Each passing test must identify the provider and account type it covered.

| Provider / account type | Current route or candidate | Connection evidence | Real mail operations | Calendar / sender-trust boundary |
| --- | --- | --- | --- | --- |
| Gmail, personal | Native Gmail API | USER-OBSERVED OAuth success: E-GMAIL-OAUTH-001 | UNVERIFIED | Calendar absent. Persistent never-spam filter implemented; live behavior unverified. |
| Outlook.com, personal | Native Microsoft Graph | UNVERIFIED | UNVERIFIED | Calendar and persistent Safe Senders absent. |
| Microsoft 365, organizational | Native Microsoft Graph | UNVERIFIED; record tenant/admin consent conditions when tested | UNVERIFIED | Calendar and persistent Safe Senders absent; no equivalence to personal Outlook assumed. |
| Yahoo Mail | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| iCloud Mail | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| AOL Mail | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| Fastmail | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| Zoho Mail | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| GMX Mail | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| mail.com | Generic IMAP/SMTP candidate | UNVERIFIED | UNVERIFIED | No provider-specific calendar, trust or reporting adapter. |
| Proton Mail through Bridge | Local Bridge-to-IMAP/SMTP candidate; Bridge and network/TLS reachability are separate prerequisites | UNVERIFIED | UNVERIFIED | No direct Proton adapter; Bridge compatibility is unproven. |
| Custom IMAP/SMTP server | Generic TLS IMAP/SMTP implementation | UNVERIFIED on a real custom server | UNVERIFIED; inventory and configuration remain incomplete | No generic persistent trust/reporting operation or calendar adapter. |
| Custom POP3 server | No POP3 implementation | NOT IMPLEMENTED | NOT IMPLEMENTED | No POP3-based folder or calendar capability is claimed. |
| Custom CalDAV calendar | No CalDAV implementation | NOT IMPLEMENTED | Not a mail transport | Calendar capability absent. |

No controlled live tests of failure handling, refresh, revocation or reconnection
are recorded yet. Manual troubleshooting during setup does not verify those
negative paths. Neither the absence of a failure nor a successful sign-in changes
an unverified cell to passed.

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
