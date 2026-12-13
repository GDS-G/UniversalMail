# UniversalMail master roadmap

This is the canonical requirements and completion register for the UniversalMail project. It covers the original email/calendar/plugin request and the later local-computer/server requirement. Keep this file current with implementation changes; record actual test results in [VERIFICATION.md](VERIFICATION.md) and procedures in [TESTING.md](TESTING.md).

**2026-12-12 · Backend 0.6.0** — [Build evidence](VERIFICATION.md#e-build-060) · [CI checks](VERIFICATION.md#e-ci-060) · [Operator guide](OPERATIONS.md). The live checks for this build remain open. The Windows service refused the connection and the Microsoft directory prerequisite remains blocked. See [E-LOCAL-002](VERIFICATION.md#e-local-002).

### Previous deployment baseline

**Reviewed:** 2026-11-30 (America/Chicago). **Audited backend:** 0.5.0 at [`9247f0701bd6484f8e2744e7b023c0e50d6d372a`](https://github.com/GDS-G/UniversalMail/tree/9247f0701bd6484f8e2744e7b023c0e50d6d372a). All 40 files in the inspected v0.5.0 archive matched that source tree. **Package at the previous review:** 0.1.4, tracked separately; it is not a connected live mail service.

**2026-11-30 result:** local Windows setup and one personal Gmail sign-in have recorded user-observed evidence. On 2026-11-30, authenticated account access, Gmail label listing, a one-message Inbox listing and retrieval of that message's API payload succeeded through the local backend: [E-GMAIL-READ-001](VERIFICATION.md#e-gmail-read-001). The UI reports backend 0.5.0; the exact deployed commit was not independently read. Microsoft remains unconfigured; app registration is blocked pending access to an authorized, manageable Entra directory: [E-MICROSOFT-SETUP-001](VERIFICATION.md#e-microsoft-setup-001). Complete provider coverage, mailbox writes, the ChatGPT tool connection and the full plugin remain unfinished. That documentation update did not change the installed application.

The initial implementation at `65d3551` is historical. Native Gmail/Graph mail and OAuth code was added afterward; the initial statement that those adapters are absent is no longer the current development status.

## How to read status

| Field | Meaning |
| --- | --- |
| **Implemented** | A concrete code path exists for the narrowly named function. It can still fail live acceptance. |
| **Partial** | A foundation exists, but the requested function or provider coverage is incomplete. |
| **Not started** | No working implementation of the requested function exists in the audited backend. A 501 response is not an implementation. |
| **Code reviewed / limited mock** | Source or selected simulated cases were inspected; this does not establish complete functional coverage. |
| **Mock/CI** | Relevant simulated regressions are represented in the reviewed historical CI run; no live provider result is implied. |
| **Linux Docker CI / CI configuration** | The recorded job exercised an actual local container or configuration syntax, only as stated in the evidence ledger. |
| **User pass** | A supplied observation establishes the explicitly scoped result; it is not an independently reproduced full test. |
| **Live pass** | A real-provider/deployment check has dated evidence for its explicitly stated scope. E-GMAIL-READ-001 records limited personal-Gmail reads; full feature-row acceptance remains open. |
| **Acceptance** | A row remains **Open** unless it explicitly says **PASS** and links supporting evidence. An observed failure or block is recorded with its cause and retest path. |

Build status, test status and acceptance are separate. No percentage is assigned to unequal requirements. A provider limitation remains an open requirement until the owner explicitly accepts a documented alternative or narrower scope. **No scope exclusions have been approved in this register.**

Evidence: [source audit](VERIFICATION.md#e-code-050), [historical 103-test report](VERIFICATION.md#e-mock-050-hist), [reviewed CI run](VERIFICATION.md#e-ci-050), [Windows observation](VERIFICATION.md#e-win-local-001), [Gmail sign-in observation](VERIFICATION.md#e-gmail-oauth-001), [scoped Gmail live reads](VERIFICATION.md#e-gmail-read-001), [Microsoft setup prerequisite block](VERIFICATION.md#e-microsoft-setup-001). The earlier screenshots' capture/observation dates were not supplied; they were recorded/reviewed here on 2026-11-29. The new read checks were directly performed on 2026-11-30. No automated suite was rerun for the November documentation update.

## Original request coverage

| Requirement | Tracked functions |
| --- | --- |
| R1 — Mainstream providers, multiple accounts and changes visible in normal inboxes | AUTH, COMP, MAIL, ORG; provider-visible acceptance applies throughout |
| R2 — Import/configure custom servers, protocols, hosts and ports | CONN, DEP-05, COMP-04 |
| R3 — Every folder; read/receive and search mail | MAIL, ORG-05 |
| R4 — Send, reply and ordinary email actions | SEND, ORG |
| R5 — Formatted emails/replies, tables and nested lists | FMT |
| R6 — Attach multiple files and download attachments | FILE |
| R7 — Junk/not-junk, persistent sender trust, phishing/reporting and blocks | TRUST; sender trust is a separate hard gate |
| R8 — Outlook-style context actions, labels and categories | ORG; explicit action/provider inventory still required |
| R9 — Calendar changes, invitations, RSVP and availability-based suggestions | CAL |
| R10 — Move original messages between accounts without forwarding or losing content | MOVE |
| R11 — Work through ChatGPT and reply autonomously within configured authority | GPT, AUTO |
| R12 — Local computer now; configured backend server later | DEP, GPT-03, OPS |

Initial provider targets are Gmail, Outlook.com, Microsoft 365, Yahoo, AOL, iCloud, Fastmail, Zoho, GMX, mail.com, an eligible Proton Bridge route to be verified, and custom servers. Other intended mainstream targets must be explicitly added and verified; this list does not silently narrow the original request. Generic protocol compatibility is a candidate route, not a support certificate.

## Feature register

Stable IDs are retained when work is split, completed or reopened. Group-level source links identify the inspected implementation/tests; individual acceptance results must link their own evidence IDs. A future provider/API limitation must include its source and affected account types, not just an unsupported flag.

### Deployment and setup

[Launchers and setup](LOCAL_SETUP.md), [server path](SERVER_SETUP.md), [setup code](../universalmail/setup_routes.py), [setup tests](../tests/test_setup.py).

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| DEP-01 | Start the local service on the user's Windows computer | Implemented | User pass: [E-WIN-LOCAL-001](VERIFICATION.md#e-win-local-001) | **PASS, scoped:** local service and setup page observed reachable. Clean-install, restart and long-running checks remain in DEP-02/04. |
| DEP-02 | Check prerequisites; generate and preserve keys; support documented local launch paths | Implemented | Mock/CI; Linux Docker CI | Open: verify clean Windows installation and the other claimed host platforms, actionable prerequisite failures and preservation of existing configuration. |
| DEP-03 | Choose this computer or a compatible backend server | Implemented | Mock/CI | Open: verify both guided paths. The selector currently supplies instructions; it does not move or remotely deploy the service. |
| DEP-04 | Persist accounts/configuration across restart and upgrade | Partial | Mock/CI for key/config preservation | Open: demonstrate restart, reboot, upgrade and rollback with the same encrypted data and account identities; link OPS-04 recovery evidence. |
| DEP-05 | Guided configuration for Google, Microsoft and custom servers | Partial | Gmail sign-in user observed; Microsoft setup prerequisite [blocked](VERIFICATION.md#e-microsoft-setup-001); setup mocks | Open: establish authorized directory access for Microsoft app registration, then complete and verify each path. Custom account entry currently uses authenticated API documentation, without a finished guided connection test. |
| DEP-06 | Run Docker/Caddy on an existing compatible Linux server | Implemented | CI configuration checks only | Open: verify an actual authorized host, external DNS/HTTPS, certificate issuance, authentication and persistence. Caddy syntax validation is insufficient. |
| DEP-07 | Let the plugin configure an authorized compatible backend server | Not started | Not run | Open: define supported hosts and access method; implement preflight, idempotent installation/configuration and observable success/recovery. Buying cloud infrastructure is not a prerequisite for using an existing server. |
| DEP-08 | Move local deployment to a server and recover/roll back | Not started | Not run | Open: transfer data and keys, adjust OAuth origins, verify backup/restore and prevent duplicate processing. Deferred until after local use; still in the original scope. |

### Accounts, sign-in and credentials

[OAuth](../universalmail/oauth.py), [provider HTTP](../universalmail/provider_http.py), [vault](../universalmail/vault.py), [OAuth tests](../tests/test_oauth.py), [regressions](../tests/test_regressions.py).

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| AUTH-01 | Unlock local configuration with the generated administration key | Implemented | User pass: [E-WIN-LOCAL-001](VERIFICATION.md#e-win-local-001) | **PASS, scoped:** authenticated local setup access observed. Remote/plugin authorization has separate gates. |
| AUTH-02 | Encrypt stored provider secrets, tokens and custom credentials | Implemented | Mock/CI | Open: verify persistence and recovery on the deployed instance; inspect failures and responses for secret exposure. Metadata is not all encrypted. |
| AUTH-03 | Connect one personal Gmail account and verify its identity | Implemented | User pass: [E-GMAIL-OAUTH-001](VERIFICATION.md#e-gmail-oauth-001) | **PASS, scoped:** real Google callback reported verified identity and saved tokens. Mail operations, refresh, calendars and MCP remain separate. |
| AUTH-04 | Connect personal Outlook.com accounts | Implemented | Mock/CI; app-registration prerequisite [blocked](VERIFICATION.md#e-microsoft-setup-001), no mailbox consent | Open: configure the Microsoft app in an authorized directory, complete real consent, verify the correct identity and persistence, then exercise the Outlook-specific mail acceptance checks. |
| AUTH-05 | Connect organizational Microsoft 365 accounts | Implemented | Mock/CI; shared app configuration [blocked](VERIFICATION.md#e-microsoft-setup-001), organizational consent not attempted | Open: configure the Microsoft app, then verify a real organizational mailbox, delegated permissions and applicable tenant/admin consent conditions. A personal Outlook result cannot close this row. |
| AUTH-06 | Connect/select multiple accounts without cross-account mistakes | Implemented | Limited mock/CI | Open: verify two accounts of the same provider plus accounts of different providers; reconnection must update only the intended identity. |
| AUTH-07 | Refresh tokens; handle expiry/revocation and reconnection | Implemented | Mock/CI only | Open: controlled live refresh, rotation, revoked/expired consent, reconnect and restart tests. A successful initial callback does not verify these cases. |
| AUTH-08 | Disconnect locally and clearly handle provider consent revocation | Partial | Local-delete code only | Open: distinguish local credential removal from revoking provider access; implement or document a verified revocation path and reject stale access. |

### Custom servers and protocols

[Account schema/API](../universalmail/main.py), [IMAP/SMTP](../universalmail/imap_smtp.py), [host policy](../universalmail/security.py). Provider-specific results belong in the [provider matrix](VERIFICATION.md#provider-verification-matrix).

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| CONN-01 | Enter/import custom account hosts, ports and credentials | Partial · Selectable IMAP TLS and optional separate SMTP credentials | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: complete editable configuration and a real connection check. Saving encrypted configuration currently does not establish that either mail server is connected. |
| CONN-02 | Select explicit IMAP TLS mode independently of port | Implemented · Selectable IMAP TLS and optional separate SMTP credentials | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: support and verify implicit TLS and STARTTLS on standard or custom ports. Current implicit TLS is selected only for port 993. |
| CONN-03 | Submit through custom SMTP with explicit TLS and ports | Implemented | Limited mock/CI | Open: verify real SSL/STARTTLS connections, authentication, accepted/refused recipients and useful server errors across claimed configurations. |
| CONN-04 | Configure distinct incoming/outgoing credentials and required authentication | Partial · Selectable IMAP TLS and optional separate SMTP credentials | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: separate SMTP credentials and applicable authentication modes. Current IMAP and SMTP share one username/password. |
| CONN-05 | Use OAuth where IMAP/SMTP providers require it | Not started | Not run | Open: implement the required provider authorization and protocol authentication, then verify expiry/refresh. Native API OAuth does not implement IMAP/SMTP OAuth. |
| CONN-06 | Receive from POP3-only/custom POP3 servers | Partial · Read-only TLS POP3 with UIDL | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: complete TLS/authentication, UIDL tracking, downloads and explicit deletion policy. Disclose that POP3 cannot supply server folders, labels or IMAP move semantics. |
| CONN-07 | Provide usable provider settings/presets and custom overrides | Not started | Not run | Open: give verified settings or explicit manual fields with useful validation. Automatic discovery is an optional method, not an assumed completed capability. |
| CONN-08 | Reach intentionally configured private/LAN servers and local bridges | Partial | Host-policy code; no live compatibility proof | Open: verify intended addressing, TLS and scoped access in local/server deployments. A broad private-host switch is not proof that a bridge works. |

### Folders, reading, search and receiving

[API routes](../universalmail/main.py), [native adapters](../universalmail/native_providers.py), [IMAP implementation](../universalmail/imap_smtp.py), [native tests](../tests/test_native.py), [regressions](../tests/test_regressions.py).

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| MAIL-01 | List all native labels/folders, including standard, custom and nested folders | Implemented | Scoped Gmail label read: [E-GMAIL-READ-001](VERIFICATION.md#e-gmail-read-001); Graph mock/CI only | Open: compare complete Gmail and Graph inventories to normal clients, including Spam/Junk, Trash, Sent, archive equivalents and provider-exposed hidden/child folders. |
| MAIL-02 | List complete custom IMAP hierarchy and localized/Unicode folders | Partial · IMAP folder decoding and UIDVALIDITY-bound action IDs | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: parse LIST hierarchy/delimiters and special folders reliably. Raw IMAP LIST strings are not a complete user-facing folder inventory. |
| MAIL-03 | Page through every native folder's messages | Implemented | First bounded Gmail Inbox page read: [E-GMAIL-READ-001](VERIFICATION.md#e-gmail-read-001); pagination not exhausted | Open: exhaust real provider pages without gaps/duplicates and preserve the selected account/folder. Test large folders and changing contents. |
| MAIL-04 | Page through custom mailboxes with stable identifiers | Partial · IMAP folder decoding and UIDVALIDITY-bound action IDs | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: verify complete pagination and UIDVALIDITY handling so stale identifiers cannot affect another message. |
| MAIL-05 | Read native messages, bodies, headers and recipients | Implemented | One matching Gmail message API payload read: [E-GMAIL-READ-001](VERIFICATION.md#e-gmail-read-001); Graph not live-tested | Open: read controlled plain/HTML/internationalized messages and nested MIME cases without unintended state changes; verify against each normal provider client. |
| MAIL-06 | Read custom-server messages and MIME content | Implemented | Code reviewed; no direct read acceptance | Open: verify actual IMAP retrieval, multipart bodies, Unicode and unread-state behavior; handle malformed/large messages clearly. |
| MAIL-07 | Download/export original RFC 822 messages | Implemented | Code reviewed; no export acceptance | Open: compare real source exports, headers, bodies and attachments. Raw export is only one dependency of cross-account migration. |
| MAIL-08 | Search selected folders and accounts | Partial · Gmail, Graph and IMAP search with per-account cursors | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: expose useful sender/recipient/subject/body/date/attachment queries, pagination and account selection. Internal IMAP SEARCH ALL is not a search feature. |
| MAIL-09 | Receive new mail reliably, including background detection for automation | Partial · Bounded Inbox polling under active rules | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: on-demand listing exists; complete polling/webhooks/change tracking, retries, subscription renewal where needed and restart-safe deduplication for unattended processing. |

### Sending, replies and drafts

[Message schema](../universalmail/main.py), [MIME](../universalmail/mime.py), [native send](../universalmail/native_providers.py), [SMTP](../universalmail/imap_smtp.py).

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| SEND-01 | Send new messages using Gmail, Graph and custom SMTP | Implemented | Mock/CI only | Open: provider acceptance plus actual receipt of a controlled message, correct account identity and clear handling of ambiguous outcomes; do not blindly retry a possibly successful send. |
| SEND-02 | Handle multiple To/Cc/Bcc recipients and partial acceptance | Implemented | Mock/CI only | Open: verify actual recipient delivery, Bcc privacy, Cc/To correctness and partial refusal reporting. Submission acceptance and delivery are different results. |
| SEND-03 | Reply/reply-all with correct recipients, context and threading | Partial · Gmail and Graph drafts, revision checks, replies and forwards | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: complete provider-native reply behavior, conversation placement, quoting and inline assets. Optional In-Reply-To/References headers alone do not satisfy this. |
| SEND-04 | Create/edit/send provider drafts and forward messages | Partial · Gmail and Graph drafts, revision checks, replies and forwards | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: persistent drafts and forwarding must work in normal mail clients, with correct recipients/content/attachments and no duplicate send on retry. |
| SEND-05 | Show the sent message correctly in the account's Sent folder | Partial | No live evidence | Open: verify native Sent behavior and implement custom SMTP auto-save/IMAP APPEND policy without missing or duplicate copies. |

### Email formatting

[MIME composer](../universalmail/mime.py), [MIME tests](../tests/test_mime.py), [native MIME tests](../tests/test_native.py). Acceptance check: T-FORMAT in [TESTING.md](TESTING.md#acceptance-checks).

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| FMT-01 | Send HTML with a plain-text alternative | Implemented | Mock/CI | Open: verify both alternatives survive actual send/reply and display correctly. HTML payload support does not establish every formatting feature. |
| FMT-02 | Tables, bold, italic, underline, links, fonts, colors and alignment | Partial · Sanitized HTML, CID images and optional quoted Gmail history | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: verify each promised formatting control in sent/received messages in Gmail and Outlook clients, recording versions and differences. |
| FMT-03 | Bullets, numbering, sub-bullets and nested numbering | Partial · Sanitized HTML, CID images and optional quoted Gmail history | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: preserve ordered/unordered nesting, indentation and numbering through composition, reply and receipt; inspect actual rendered messages. |
| FMT-04 | Preserve quoted history, signatures and inline images in replies | Partial · Sanitized HTML, CID images and optional quoted Gmail history | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: correct quote structure, signatures, CID resources and original context across provider reply paths; links alone are not inline attachments. |
| FMT-05 | Produce usable, compatible rich email content through ChatGPT | Partial · Sanitized HTML, CID images and optional quoted Gmail history | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: define supported markup, handle untrusted content and generate consistent output with meaningful rendering checks. A separate graphical Outlook-style editor is not an additional requirement. |

### Attachments and file transfer

[Attachment schema/routes](../universalmail/main.py), [MIME](../universalmail/mime.py), [MIME tests](../tests/test_mime.py).

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| FILE-01 | Attach multiple files to a message | Implemented | Mock/CI; no real byte-integrity proof | Open: multiple real attachments must arrive with correct names/types/bytes. Current cap is 25 files and 20 MiB decoded total; provider/MIME limits must be handled separately. |
| FILE-02 | List and download individual Gmail/Outlook attachments | Partial · MIME leaf extraction, chunked reads and CID composition | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: complete native attachment listing/download and verify bytes, names and MIME types. Exporting an entire .eml is not the requested individual download. |
| FILE-03 | Compose inline/CID attachments and preserve them on reply | Partial · MIME leaf extraction, chunked reads and CID composition | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: build correct related MIME/provider payloads and verify images render from their attached bytes, including nested message cases. |
| FILE-04 | Download individual attachments from custom IMAP | Implemented | Code reviewed; limited MIME coverage | Open: verify actual extraction, filenames/types and hashes across controlled nested/Unicode attachment cases. |
| FILE-05 | Handle provider file limits and usable ChatGPT upload/download flows | Partial · MIME leaf extraction, chunked reads and CID composition | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: complete bounded file staging/transfer, clear size failures and provider-required upload sessions or streaming; verify files reach the intended tool and mailbox. |

### Mailbox organization and context actions

[API operation inventory](../universalmail/main.py), [native actions](../universalmail/native_providers.py), [custom actions](../universalmail/imap_smtp.py), [move regressions](../tests/test_regressions.py).

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| ORG-01 | Mark messages read/unread | Implemented | Code reviewed; no flag-state acceptance | Open: verify native and custom flags persist and appear in normal clients, without changing unrelated items. |
| ORG-02 | Star/flag messages, follow up and set applicable importance/reminders | Partial · Provider-dependent flags, filing, folder lifecycle, labels, categories and batch results | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: complete and verify Gmail stars and Outlook follow-up/importance behavior with explicit provider differences. |
| ORG-03 | Move messages between folders in one account | Implemented | Mock/CI | Open: verify source/destination state, new identifiers and preservation of unrelated deleted messages. IMAP MOVE/UIDPLUS tests do not establish live server behavior. |
| ORG-04 | Copy, archive, trash/delete, restore and permanently delete where supported | Partial · Provider-dependent flags, filing, folder lifecycle, labels, categories and batch results | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: distinct provider-aware operations and recovery. Gmail archive removes INBOX; there is no invented universal ARCHIVE label. Verify irreversible operations only with explicit test scope. |
| ORG-05 | Create, rename and delete folders | Partial · Provider-dependent flags, filing, folder lifecycle, labels, categories and batch results | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: provider-native folder lifecycle, nested destinations and effects visible in the normal inbox client. |
| ORG-06 | Manage/apply/remove labels and categories | Partial · Provider-dependent flags, filing, folder lifecycle, labels, categories and batch results | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: general Gmail label CRUD/multiple-label changes and Outlook category CRUD/application without dropping unrelated metadata. |
| ORG-07 | Manage relevant rules, filters and sweep-style actions | Partial | Gmail never-spam filter only | Open: enumerate and implement provider rules/filter operations; distinguish a persistent provider rule from an app-side process that requires the service running. |
| ORG-08 | Apply bulk actions with clear per-item results | Partial · Provider-dependent flags, filing, folder lifecycle, labels, categories and batch results | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: account-scoped batching, partial-failure reporting, retries and no false all-succeeded result. |
| ORG-09 | Complete an explicit Outlook-style context-action/provider inventory | Partial · Provider-dependent flags, filing, folder lifecycle, labels, categories and batch results | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: cover reply/reply-all/forward, drafts, copy/move, archive, delete/restore, read/flags, categories, junk/trust/report/block, rules, ignore/mute, snooze/pin and other client/version-specific actions. Record each as supported, pending or a specifically accepted limitation; a blanket all-actions claim is prohibited. |

### Junk, persistent sender trust and reporting

[Gmail not-spam/filter code](../universalmail/native_providers.py), [explicit unsupported routes](../universalmail/main.py), [filter tests](../tests/test_native.py). Acceptance checks: T-SENDER-TRUST and T-REPORT.

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| TRUST-01 | Mark a message junk/not junk and move it appropriately | Partial · Graph reporting separated from filing and Gmail filtering | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: verify current-message classification and location separately for each provider. Moving a message does not prove spam training or persistent sender trust. |
| TRUST-02 | Persistently keep a Gmail sender out of spam | Implemented | Mock/CI only | Open: inspect the saved exact-sender never-spam filter, reconnect and check a later controlled message. Existing message handling and conflicting rules/blocks remain separate. |
| TRUST-03 | Persistently mark Outlook/Microsoft senders safe | Partial · Separate Exchange PowerShell helper, no direct Graph Safe Senders | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: supported, verified mailbox-level Safe Senders mechanism for Outlook.com and Microsoft 365 separately. Returning 501 honestly does not complete this requirement. |
| TRUST-04 | Persist sender trust for other/custom providers | Not started | Not run | Open: implement a provider-supported mechanism where available, with normal-client-visible persistence. Generic IMAP folder moves cannot stand in for it. |
| TRUST-05 | Actually report spam, phishing and supported abuse categories | Partial · Graph reporting separated from filing and Gmail filtering | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: invoke the provider's reporting mechanism and verify acknowledgment. Changing labels/folders or moving to Junk is not reporting. |
| TRUST-06 | Block/unblock senders and resolve conflicts with trust rules | Partial · Separate Exchange PowerShell helper, no direct Graph Safe Senders | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: persistent provider state, explicit sender/domain scope and reconciliation of contradictory blocks/filters without overstating future delivery guarantees. |
| TRUST-07 | Return exact semantics and limitations for each provider | Partial · Graph reporting separated from filing and Gmail filtering | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: distinguish move, classify, train, allowlist and report in tool/UI results; any provider limitation remains open until the owner accepts a specific alternative or scope change. |

### Calendars and meeting scheduling

[Calendar actions](../universalmail/calendar.py) require separate calendar consent. [CalDAV](../universalmail/standards.py) is read-only.

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| CAL-01 | Authorize calendars and list selected calendars/events across accounts | Partial · Opt-in Google and Microsoft calendar actions | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: Google, Microsoft and agreed custom-calendar account paths with appropriate scopes, complete inventories and correct account/calendar selection. |
| CAL-02 | Create, update and delete calendar events | Partial · Opt-in Google and Microsoft calendar actions | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: verify titles, times, locations, attendees, reminders and organizer state in normal calendar clients. |
| CAL-03 | Send meeting invitations, updates and cancellations | Partial · Opt-in Google and Microsoft calendar actions | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: provider-native event/invitation semantics and correct attendee receipt/state; an ordinary email containing a date is insufficient. |
| CAL-04 | Accept, decline or tentatively respond to invitations | Partial · Opt-in Google and Microsoft calendar actions | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: attendee response and organizer-visible RSVP state, including updates/cancellations and relevant shared-calendar constraints. |
| CAL-05 | Read availability/free-busy and detect conflicts across selected calendars | Partial · Native occurrence views, selected-calendar conflict checks and zoned suggestions | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: combine accessible calendars, handle busy/tentative/all-day events and report unavailable attendee data honestly. |
| CAL-06 | Recommend meeting dates/times from current availability | Partial · Native occurrence views, selected-calendar conflict checks and zoned suggestions | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: use meeting length, selected calendars, time zones and user preferences; explain conflicts and recheck availability before booking. |
| CAL-07 | Handle recurrence, exceptions, time zones and daylight saving | Partial · Native occurrence views, selected-calendar conflict checks and zoned suggestions | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: verify series/instance edits, recurrence expansion, DST boundaries and consistent organizer/attendee times. |
| CAL-08 | Support appropriate custom-calendar standards and calendar attachments | Partial · Read-only CalDAV REPORT and iCalendar parsing | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: CalDAV/iCalendar paths as applicable, including invite parsing/response. IMAP/POP3/SMTP configuration alone does not provide a calendar service. |

### Cross-account moves preserving the original message

[Transfer operations](../universalmail/transfer.py) retain the source by default. Metadata fidelity and Outlook destinations remain open.

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| MOVE-01 | Import/append original mail into a different account without forwarding | Partial · Gmail and UIDPLUS destinations, durable copy checks and separate Gmail-pair trash step | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: preflight destination capability/limits and complete real Gmail/Graph/IMAP destination paths where supported. Creating a draft or forwarding is not an accepted substitute. |
| MOVE-02 | Preserve original content, formatting, headers, timestamps and attachments | Partial · Gmail and UIDPLUS destinations, durable copy checks and separate Gmail-pair trash step | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: compare source/destination bodies, headers, MIME, inline resources and file hashes. Disclose provider-normalized metadata/IDs/thread behavior; exact-preservation limitations require explicit owner acceptance. |
| MOVE-03 | Map destination folders, labels, categories and message flags | Partial · Gmail and UIDPLUS destinations, durable copy checks and separate Gmail-pair trash step | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: defined mapping and provider-visible state, with clear handling of metadata that has no destination equivalent. |
| MOVE-04 | Run durable, deduplicated and resumable transfer jobs | Partial · Gmail and UIDPLUS destinations, durable copy checks and separate Gmail-pair trash step | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: survive timeout/restart, reconcile uncertain import outcomes and prevent duplicate destination items. |
| MOVE-05 | Remove the source only after destination verification | Partial · Gmail and UIDPLUS destinations, durable copy checks and separate Gmail-pair trash step | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: verify imported content first; keep the source on any ambiguity/failure and record a recoverable audit trail and destination identity. |
| MOVE-06 | Verify each claimed account-pair direction and recovery path | Not started | Not run | Open: test Gmail-to-Outlook, Outlook-to-Gmail and claimed custom-provider directions independently, including failure/retry and no unintended source loss. |

### ChatGPT plugin and MCP connection

[MCP gateway](../universalmail/gateway.py) and [local stdio](../universalmail/stdio.py) require a configured client and an active grant.

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| GPT-01 | Expose structured MCP tools for implemented mail/calendar operations | Partial · 26 scoped tools, stdio and HTTP, hosted client unverified | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: discovery, schemas, account selection, paging, attachments, errors and accurate capabilities on an actual supported transport. |
| GPT-02 | Authenticate the plugin to the intended owner and backend | Partial · 26 scoped tools, stdio and HTTP, hosted client unverified | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: supported authentication/session behavior and rejection of unauthorized calls; the local setup API key by itself is not completed MCP authorization. |
| GPT-03 | Reach the user's local computer through a supported private connection | Partial · 26 scoped tools, stdio and HTTP, hosted client unverified | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: verify a supported bridge/client/tunnel arrangement. Hosted ChatGPT's localhost does not identify the user's Windows machine. |
| GPT-04 | Bind the installed plugin to local/server tools and files | Not started | Not run | Open: correct endpoint, version, account scope, upload/download handoff and clear configuration/status within the actual installed plugin. |
| GPT-05 | Verify complete ChatGPT-to-backend-to-provider workflows | Not started | Not run | Open: real tool discovery, controlled read and authorized writes with provider-visible outcomes. Success through an unrelated Gmail/Outlook connector is not UniversalMail evidence. |

### Authorized autonomous responses

The [worker](../universalmail/automation.py) runs only owner-configured rules. It does not guarantee complete detection.

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| AUTO-01 | Configure the owner's autonomous reply scope and stop conditions | Partial · Owner-only literal templates, bounded poller, deduplication and activity log | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: explicit accounts, allowed senders/topics/actions, draft/send policy, recipient boundaries, escalation and a usable off switch. |
| AUTO-02 | Detect/process incoming mail reliably while running | Partial · Owner-only literal templates, bounded poller, deduplication and activity log | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: persistent worker/queue, change tracking, retries and recovery; integrate MAIL-09 without repeated processing after restart. |
| AUTO-03 | Draft/reply with context while treating message content as untrusted input | Partial · Owner-only literal templates, bounded poller, deduplication and activity log | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: email bodies/attachments cannot grant authority, alter rules/recipients, expose credentials or issue commands. Verify context handling and authorized response policy. |
| AUTO-04 | Prevent duplicate sends, reply loops and uncontrolled processing | Partial · Owner-only literal templates, bounded poller, deduplication and activity log | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: idempotency/outcome reconciliation, loop detection, rate bounds and scoped error escalation for actual autonomous runs. |
| AUTO-05 | Inspect, pause and audit autonomous activity | Partial · Owner-only literal templates, bounded poller, deduplication and activity log | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: user-visible decisions/actions, review where configured, pause/revoke behavior and restart/recovery with no unlogged sends. |

### Provider compatibility coverage

The detailed [provider verification matrix](VERIFICATION.md#provider-verification-matrix) is authoritative for observed provider results. This roster is the initial coverage target, not a universal compatibility claim.

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| COMP-01 | Gmail, Outlook.com and Microsoft 365 | Partial | Gmail OAuth user pass and scoped live reads: [E-GMAIL-READ-001](VERIFICATION.md#e-gmail-read-001); Microsoft app setup [blocked](VERIFICATION.md#e-microsoft-setup-001), mail unverified | Open: real mail and applicable calendar/trust/reporting checks for each account class, with limits documented separately. |
| COMP-02 | Yahoo, AOL, iCloud, Fastmail, Zoho, GMX, mail.com and other mainstream services | Partial | Generic IMAP/SMTP candidates only | Open: verify each named provider and expand the roster for other intended mainstream providers rather than assuming compatibility. Authentication and applicable calendar/trust limits need evidence. |
| COMP-03 | Proton Mail through an eligible supported Bridge path | Not started | Not run | Open: verify Bridge prerequisites, local networking/TLS and actual behavior; do not claim a direct Proton adapter or assume generic IMAP makes it work. |
| COMP-04 | Custom domains and nonstandard servers | Partial · POP3, CalDAV and account-specific action metadata | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: verify representative configured IMAP/SMTP and POP3 servers, applicable custom calendars and explicit supported authentication/security modes. |
| COMP-05 | Publish an accurate action-by-provider capability matrix | Partial · POP3, CalDAV and account-specific action metadata | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: separate implemented, unsupported and live-verified operations per provider/account type. Add newly requested mainstream targets explicitly; no silent exclusion closes 'all mainstream'. |

### Operations, recovery and release readiness

[Authentication](../universalmail/auth.py), [security](../universalmail/security.py), [CI workflow](../.github/workflows/tests.yml), [deployment docs](SERVER_SETUP.md). These are engineering dependencies for reliable delivery of the requested features, not a separate multi-user product.

| ID | Function / scope | Development | Verification | Acceptance / remaining work |
| --- | --- | --- | --- | --- |
| OPS-01 | Protect owner API access and redact credentials | Implemented | Mock/CI | Open: verify deployed authentication/error/log behavior, including the eventual MCP endpoint; API-key service remains single-owner. |
| OPS-02 | Bound requests/files/rates and apply the deployment's network policy | Partial · MCP request checks and shared action audit records | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: complete applicable resource bounds and egress/DNS-rebinding defenses; hostname checks alone do not establish a complete policy. |
| OPS-03 | Provide useful diagnostics and an action audit trail | Partial · MCP request checks and shared action audit records | [Build evidence](VERIFICATION.md#e-build-060) (scope varies) | Open: account/action-scoped results, partial failures, recovery guidance and auditable writes without recording private message bodies or credentials. |
| OPS-04 | Back up/restore keys and data; upgrade and recover reliably | Partial | Documentation/key-preservation foundation | Open: demonstrate restore/rollback with decryptable credentials and correct OAuth configuration on each claimed deployment mode. |
| OPS-05 | Produce reproducible, reviewed releases and meaningful regression coverage | Partial | [E-CI-060](VERIFICATION.md#e-ci-060) and historical [E-CI-050](VERIFICATION.md#e-ci-050) | Open: dependency locking/scanning, versioned packages and targeted regression evidence. Documentation-only changes do not imply a new runtime release. |
| OPS-06 | Accept the full original plugin scope | Not started | Not run | Open: all required rows accepted for their claimed providers/modes, or specifically recorded owner-approved scope changes; install/use instructions, evidence and delivered versions agree. |
## Delivery milestones and dependencies

These gates give the work an order; they are not promised dates or automatic completion claims. Work within a gate can proceed in parallel where dependencies permit.

| Gate | Outcome and dependencies | Current status / next evidence |
| --- | --- | --- |
| G0 — Local access and first identity | DEP-01, AUTH-01, AUTH-03 | **Scoped user-observed pass:** Windows setup/unlock and one personal Gmail callback. Remaining installation/persistence cases stay open. |
| G1 — Verified basic mailbox use | Real Gmail reads first; then Outlook.com, Microsoft 365 and custom-server connections and controlled mail checks | **In progress:** initial Gmail label, Inbox-list and message-payload reads passed. Microsoft app registration is [blocked on authorized directory access](VERIFICATION.md#e-microsoft-setup-001). Full inventory/pagination/client comparison, controlled message cases, other account classes and authorized write/file checks remain. T-INVENTORY, T-OAUTH, T-SEND, T-ATTACH. |
| G2 — Useful local ChatGPT connection | GPT-01–05 after at least one verified mailbox read; begin with authenticated read tools | **Partial.** [Build evidence](VERIFICATION.md#e-build-060) covers development checks. Full provider and installed-client acceptance remains open. |
| G3 — Complete everyday mail and compatibility | CONN, MAIL, SEND, FMT, FILE, ORG, COMP | **Partial.** Finish the operation/provider inventory and live acceptance, including requested formatting and multi-file handling. |
| G4 — Persistent sender trust and real reporting | TRUST, separately from movement/classification | **Partial.** [Build evidence](VERIFICATION.md#e-build-060) covers development checks. Full provider and installed-client acceptance remains open. |
| G5 — Calendars and recommendations | CAL plus selected account authorization | **Partial.** [Build evidence](VERIFICATION.md#e-build-060) covers development checks. Full provider and installed-client acceptance remains open. |
| G6 — Verified cross-account moves | MOVE depends on reliable export, destination import and attachment verification | **Partial.** [Build evidence](VERIFICATION.md#e-build-060) covers development checks. Full provider and installed-client acceptance remains open. |
| G7 — Authorized autonomous replies | AUTO depends on reliable mail, receiving, GPT integration and explicit configured rules | **Partial.** [Build evidence](VERIFICATION.md#e-build-060) covers development checks. Full provider and installed-client acceptance remains open. |
| G8 — Configured backend server and migration | DEP-06–08, remote GPT path and OPS recovery | **Deferred by local-first preference, still required.** Existing-host launcher foundation; real server, configuration and migration evidence missing. T-SERVER. |
| G9 — Full requested plugin acceptance | Every required feature/provider/deployment claim and OPS release evidence | **Open.** No pending feature may be hidden behind a smaller milestone's success. T-RELEASE and the complete acceptance record. |

A smaller local Gmail release can be useful and can be labeled as such. It must not be described as the completed universal email/calendar/autonomy plugin while the other original requirements remain open.

## Definition of complete

A feature is complete only when its actual implemented operation is reachable through the intended user flow, and evidence records the version, provider/account type, environment, observer, expected outcome and actual outcome. For mailbox/calendar writes, verify the resulting state in the provider; for send tests, distinguish acceptance from receipt and rendering.

Acceptance must cover the row's promised semantics and relevant failure/recovery cases. A health check, successful OAuth callback, mock suite, static capability flag or honest unsupported error cannot substitute for those results. A later regression reopens the affected row without erasing earlier evidence.

The full plugin is complete when all required rows have accepted evidence across the claimed providers and local/server modes, the installed tools and documented capabilities agree, and remaining limitations have explicit recorded owner acceptance. No separate graphical editor, paid host, cloud-purchase flow or multi-user service is silently added as a prerequisite.

## Keeping this register consistent

1. Before implementation work, read this register, the [evidence ledger](VERIFICATION.md) and [acceptance checks](TESTING.md). Identify affected feature IDs and the current gate.
2. In the same commit/PR as a behavior change, update affected development status and remaining acceptance. Do not update verification to passed before a test actually occurs.
3. After a test/observation, append evidence with its true provenance and date; update only the rows/provider cells it establishes. Keep failed/blocked results and link retests.
4. Preserve stable feature/evidence IDs. Add new requirements or scope decisions explicitly; record regressions and approved exceptions instead of silently deleting rows.
5. Keep backend, installed plugin, deployed checkout and documentation revisions distinct. A GitHub commit does not install itself on the user's computer.
6. Follow the repository [AGENTS.md](../AGENTS.md) and [PR checklist](../.github/PULL_REQUEST_TEMPLATE.md). Documentation-only work needs consistency/link review, not live mailbox mutations or unnecessary runtime tests.

This is a maintained project record during development and verification work; it is not a background monitoring service.

## Decisions and change record

| Recorded / reviewed | Decision or evidence | Consequence |
| --- | --- | --- |
| 2026-11-29 | Canonical register created from original requirements and exact v0.5.0 source audit | Replaces the short milestone backlog; earlier initial-commit status is historical. |
| 2026-11-29 | User-provided Windows and Gmail callback observations recorded; actual observation dates unavailable | Only the narrowly scoped setup/unlock and Gmail connection rows pass. |
| 2026-11-29 | Historical CI run 43359841422 from 2026-11-13 reviewed as successful | Relevant mock/container/configuration evidence retained; no new run or live mail result claimed. |
| 2026-11-29 | Existing preference: local computer first, configured server later | Server configuration/migration is deferred, not removed from completion criteria. |
| 2026-11-29 | No owner-approved removal of original requirements recorded | Provider blocks and exact-migration limitations remain open until resolved or explicitly accepted. |
| 2026-11-30 | Direct local Gmail read checks succeeded: 28 labels, one Inbox result and its matching multipart message payload; E-GMAIL-READ-001 | Updates scoped verification only. MAIL-01/03/05 and G1 remain open; Microsoft configuration, writes, files and MCP are not established. |
| 2026-11-30 | Microsoft setup reached a directory-access prerequisite block; E-MICROSOFT-SETUP-001 | App remains unconfigured. No app/secret/Graph permission changes, mailbox consent or Outlook API checks occurred; both Microsoft account types remain unverified. |
| 2026-12-12 | Backend 0.6.0 and local client tests | [Build evidence](VERIFICATION.md#e-build-060) and [access retest](VERIFICATION.md#e-local-002). No scope reductions. |
