"""Durable single-message copy with separate, freshly verified Gmail cleanup."""

import base64
import hashlib
import json

from . import actions, vault
from . import imap_smtp as imap
from . import native_providers as native
from .actions import Id, segment
from .gateway import WRITE, check, operation
from .provider_http import ProviderError, authorized
from .security import decrypt_secret, encrypt_secret


def init(con):
    con.execute("""CREATE TABLE IF NOT EXISTS transfers(
        id TEXT PRIMARY KEY, details TEXT, state TEXT, destination TEXT)""")


def save(job, state, remote=None):
    with vault.connection() as con:
        con.execute(
            "UPDATE transfers SET state=?,destination=COALESCE(?,destination) WHERE id=?",
            (state, encrypt_secret(remote) if remote else None, job),
        )


def verify(a, mid, folder, expected):
    return hashlib.sha256(actions.original(a, mid, folder)).hexdigest() == expected


def insert(a, raw, folder):
    if a["kind"] == "gmail":
        if folder != "INBOX" and not folder.startswith("Label_"):
            raise ProviderError(400, "Use INBOX or a user label")
        result = authorized(
            a,
            "POST",
            native.GMAIL + "/messages",
            params={"internalDateSource": "dateHeader"},
            json_body={"raw": base64.urlsafe_b64encode(raw).decode(), "labelIds": [folder]},
        )
        return result["id"]
    with imap.imap_connection(a["config"]) as conn:
        if "UIDPLUS" not in imap._capabilities(conn):
            raise ProviderError(501, "Destination must support APPENDUID")
        typ, _ = conn.append(imap._imap_mailbox(folder), None, None, raw)
        if typ != "OK":
            raise ProviderError(502, "APPEND rejected")
        epoch, uid = conn.response("APPENDUID")[1][0].split()
        return f"{int(epoch)}:{int(uid)}"


@operation(WRITE)
def copy_original(
    account_id: Id,
    message_id: Id,
    destination_account: Id,
    source_folder: Id = "INBOX",
    destination_folder: Id = "INBOX",
):
    """Import raw MIME to a different Gmail or UIDPLUS IMAP mailbox. Deduplicate, compare bytes and always retain the source."""
    src = check(account_id, WRITE)
    dst = check(destination_account, WRITE)
    if account_id == destination_account or src["email"].casefold() == dst["email"].casefold():
        raise ProviderError(400, "Choose different mailboxes")
    if src["kind"] not in ("gmail", "custom", "outlook") or dst["kind"] not in ("gmail", "custom"):
        raise ProviderError(501, "No verified non-draft Outlook destination import")
    raw = actions.original(src, message_id, source_folder)
    if not raw or len(raw) > 20 * 1024 * 1024:
        raise ProviderError(413, "Import requires 1 byte to 20 MiB")
    details = [
        account_id,
        message_id,
        source_folder,
        destination_account,
        destination_folder,
        hashlib.sha256(raw).hexdigest(),
    ]
    job = vault.digest(json.dumps(details[:-1]))
    with vault.connection() as con:
        init(con)
        fresh = con.execute(
            "INSERT OR IGNORE INTO transfers VALUES (?,?,'UNKNOWN',NULL)",
            (job, encrypt_secret(json.dumps(details))),
        ).rowcount
        state, remote, stored = con.execute(
            "SELECT state,destination,details FROM transfers WHERE id=?", (job,)
        ).fetchone()
    if json.loads(decrypt_secret(stored)) != details:
        raise ProviderError(409, "Source changed. Reconcile the previous job first.")
    if fresh:
        try:
            remote = insert(dst, raw, destination_folder)
            save(job, "IMPORTED", remote)
        except Exception:
            return dict(
                job_id=job, state="UNKNOWN", status="PARTIAL", source_removed=False, retry_safe=False
            )
    elif not remote or state in ("TRASH_REQUESTED", "TRASHED"):
        return dict(job_id=job, state=state, status="PARTIAL", retry_safe=False)
    else:
        remote = decrypt_secret(remote)
    matched = verify(dst, remote, destination_folder, details[-1])
    state = "BYTE_MATCH" if matched else "MISMATCH"
    if dst["kind"] == "gmail" and destination_folder not in native.message(dst, remote).get("labelIds", []):
        state = "FOLDER_UNVERIFIED"
    with vault.connection() as con:
        con.execute(
            "UPDATE transfers SET state=? WHERE id=? AND state NOT IN ('TRASH_REQUESTED','TRASHED')",
            (state, job),
        )
    return dict(
        job_id=job,
        state=state,
        destination_id=remote,
        bytes_equal=matched,
        status="PARTIAL",
        source_removed=False,
        provider_metadata_verified=False,
    )


@operation(WRITE)
def trash_verified_source(account_id: Id, job_id: Id):
    """Explicit second step for Gmail to Gmail only. Trash the source after fresh byte and folder checks. Never purge. Flags and internal timestamps can differ."""
    src = check(account_id, WRITE)
    with vault.connection() as con:
        init(con)
        row = con.execute(
            "SELECT details,destination FROM transfers WHERE id=? AND state='BYTE_MATCH'", (job_id,)
        ).fetchone()
    if not row:
        raise ProviderError(409, "No verified copy")
    owner, mid, folder, target, dest_folder, digest = json.loads(decrypt_secret(row[0]))
    dst = check(target, WRITE)
    remote = decrypt_secret(row[1])
    if account_id != owner or src["kind"] != "gmail" or dst["kind"] != "gmail":
        raise ProviderError(409, "Gmail pair required")
    labels = native.message(dst, remote).get("labelIds", [])
    if (
        dest_folder not in labels
        or "TRASH" in labels
        or not verify(src, mid, folder, digest)
        or not verify(dst, remote, dest_folder, digest)
    ):
        raise ProviderError(409, "Copy changed or unavailable. Source retained.")
    with vault.connection() as con:
        if not con.execute(
            "UPDATE transfers SET state='TRASH_REQUESTED' WHERE id=? AND state='BYTE_MATCH'", (job_id,)
        ).rowcount:
            raise ProviderError(409, "Already requested")
    authorized(src, "POST", native.GMAIL + "/messages/" + segment(mid) + "/trash")
    if "TRASH" not in native.message(src, mid).get("labelIds", []):
        raise ProviderError(409, "Trash state uncertain. Inspect both accounts.")
    save(job_id, "TRASHED")
    return dict(status="VERIFIED", source_in_trash=True, permanently_deleted=False)
