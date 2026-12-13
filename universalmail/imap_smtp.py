"""Generic encrypted IMAP/SMTP; never EXPUNGE unrelated deleted messages."""

from imapclient.imap_utf7 import encode, decode
import email
import imaplib
import smtplib
import ssl
from contextlib import contextmanager
from email.policy import default

from .provider_http import ProviderError
from .security import validate_mail_hostname


def _imap_mailbox(name: str) -> str:
    if not name or any(c in name for c in ("\r", "\n", '"', "\\")):
        raise ValueError("Invalid IMAP mailbox")
    return '"' + encode(name).decode("ascii") + '"'


def _capabilities(conn):
    return {x.decode().upper() if isinstance(x, bytes) else x.upper() for x in conn.capabilities}


@contextmanager
def imap_connection(cfg: dict):
    host, port = cfg["imap_host"], cfg["imap_port"]
    validate_mail_hostname(host, port)
    mode = cfg.get("imap_security") or ("ssl" if port == 993 else "starttls")
    if mode not in ("ssl", "starttls"):
        raise ValueError("Invalid TLS mode")
    if mode == "ssl":
        conn = imaplib.IMAP4_SSL(host, port, ssl_context=ssl.create_default_context(), timeout=20)
    else:
        conn = imaplib.IMAP4(host, port, timeout=20)
    try:
        if mode == "starttls":
            if "STARTTLS" not in _capabilities(conn):
                raise ValueError("IMAP server does not support STARTTLS")
            conn.starttls(ssl_context=ssl.create_default_context())
        conn.login(cfg["username"], cfg["password"])
        typ, data = conn.capability()
        if typ == "OK" and data and data[0]:
            conn.capabilities = tuple(data[0].split())
        yield conn
    finally:
        try:
            conn.logout()
        except Exception:
            pass


def _select(conn, folder: str, readonly: bool):
    typ, payload = conn.select(_imap_mailbox(folder), readonly=readonly)
    if typ != "OK":
        raise ValueError("Could not open IMAP folder")
    return int(payload[0])


def list_folders(cfg: dict):
    with imap_connection(cfg) as conn:
        typ, data = conn.list()
        if typ != "OK":
            raise RuntimeError("IMAP LIST failed")
        return [x.decode(errors="replace") for x in (data or []) if x]


def list_messages(cfg: dict, folder: str = "INBOX", limit: int = 30):
    with imap_connection(cfg) as conn:
        _select(conn, folder, True)
        typ, data = conn.uid("SEARCH", None, "ALL")
        if typ != "OK":
            raise RuntimeError("IMAP SEARCH failed")
        uids = data[0].split()[-limit:]
        result = []
        for uid in reversed(uids):
            typ, items = conn.uid(
                "FETCH", uid, "(BODY.PEEK[HEADER.FIELDS (FROM TO SUBJECT DATE MESSAGE-ID)] FLAGS)"
            )
            if typ != "OK":
                raise RuntimeError("IMAP FETCH failed; listing is incomplete")
            header = next((item[1] for item in items if isinstance(item, tuple)), b"")
            msg = email.message_from_bytes(header, policy=default)
            result.append(
                {
                    "uid": uid.decode(),
                    "from": str(msg.get("From", "")),
                    "to": str(msg.get("To", "")),
                    "subject": str(msg.get("Subject", "")),
                    "date": str(msg.get("Date", "")),
                    "message_id": str(msg.get("Message-ID", "")),
                }
            )
        return result


def raw_message(cfg: dict, folder: str, uid: int, validity=None) -> bytes:
    with imap_connection(cfg) as conn:
        _select(conn, folder, True)
        if validity is not None and int(conn.response("UIDVALIDITY")[1][0]) != validity:
            raise ProviderError(409, "Folder identity changed. Refresh inventory.")
        typ, items = conn.uid("FETCH", str(uid), "(BODY.PEEK[])")
        if typ != "OK":
            raise LookupError("Could not fetch message")
        data = next((item[1] for item in items if isinstance(item, tuple)), None)
        if not data:
            raise LookupError("Message not found")
        return data


def _require_uid(conn, uid):
    if uid <= 0:
        raise ValueError("UID must be positive")
    typ, data = conn.uid("SEARCH", None, "UID", str(uid))
    if typ != "OK" or not data or str(uid).encode() not in data[0].split():
        raise LookupError("Message UID not found")


def set_flag(cfg: dict, folder: str, uid: int, flag: str, enabled: bool, validity=None):
    if flag not in ("\\Seen", "\\Flagged"):
        raise ValueError("Unsupported flag")
    with imap_connection(cfg) as conn:
        _select(conn, folder, False)
        if validity is not None and int(conn.response("UIDVALIDITY")[1][0]) != validity:
            raise ProviderError(409, "Folder identity changed. Refresh inventory.")
        _require_uid(conn, uid)
        typ, _ = conn.uid(
            "STORE", str(uid), "+FLAGS.SILENT" if enabled else "-FLAGS.SILENT", "(" + flag + ")"
        )
        if typ != "OK":
            raise RuntimeError("IMAP flag modification failed")


def move_message(cfg: dict, source: str, dest: str, uid: int, validity=None):
    if source == dest:
        raise ValueError("Source and destination must differ")
    with imap_connection(cfg) as conn:
        _select(conn, source, False)
        if validity is not None and int(conn.response("UIDVALIDITY")[1][0]) != validity:
            raise ProviderError(409, "Folder identity changed. Refresh inventory.")
        caps = _capabilities(conn)
        if "MOVE" not in caps and "UIDPLUS" not in caps:
            raise ProviderError(501, "Safe move requires MOVE or UIDPLUS; source preserved")
        _require_uid(conn, uid)
        if "MOVE" in caps:
            typ, _ = conn.uid("MOVE", str(uid), _imap_mailbox(dest))
            if typ != "OK":
                raise RuntimeError("IMAP MOVE failed")
        else:
            typ, _ = conn.uid("COPY", str(uid), _imap_mailbox(dest))
            if typ != "OK":
                raise RuntimeError("IMAP COPY failed; source preserved")
            typ, _ = conn.uid("STORE", str(uid), "+FLAGS.SILENT", "(\\Deleted)")
            if typ != "OK":
                raise ProviderError(
                    409, "Copied but source was not removed; inspect both folders before retrying"
                )
            typ, _ = conn.uid("EXPUNGE", str(uid))
            if typ != "OK":
                raise ProviderError(
                    409, "Copied and source flagged deleted, but removal is unverified; do not blindly retry"
                )


def send_message(cfg: dict, raw: bytes, recipients: list[str], sender: str):
    host, port = cfg["smtp_host"], cfg["smtp_port"]
    validate_mail_hostname(host, port)
    if cfg["smtp_security"] not in ("ssl", "starttls"):
        raise ValueError("Unencrypted SMTP is not supported")
    smtp = (
        smtplib.SMTP_SSL(host, port, context=ssl.create_default_context(), timeout=20)
        if cfg["smtp_security"] == "ssl"
        else smtplib.SMTP(host, port, timeout=20)
    )
    with smtp:
        if cfg["smtp_security"] == "starttls":
            smtp.ehlo()
            smtp.starttls(context=ssl.create_default_context())
            smtp.ehlo()
        smtp.login(cfg.get("smtp_username") or cfg["username"], cfg.get("smtp_password") or cfg["password"])
        refused = smtp.sendmail(sender, recipients, raw)
    return {
        "submitted_to_smtp": True,
        "accepted_recipients": [x for x in recipients if x not in refused],
        "refused_recipients": list(refused),
        "delivered": "unverified",
        "retry_safe": False,
    }


def inventory(cfg):
    from imapclient.response_parser import parse_response

    with imap_connection(cfg) as conn:
        typ, rows = conn.list()
        if typ != "OK":
            raise RuntimeError("LIST failed")
        result = []
        for row in rows or []:
            if not row:
                continue
            flags, delimiter, name = parse_response([row])
            result.append(
                dict(
                    name=decode(name),
                    delimiter=delimiter.decode() if delimiter else None,
                    flags=[f.decode() for f in flags],
                )
            )
        return {"items": result, "next_page_token": None}


def page(cfg, folder, limit, cursor=None, query=None):
    with imap_connection(cfg) as conn:
        _select(conn, folder, True)
        validity = int(conn.response("UIDVALIDITY")[1][0])
        before = 2**32
        if cursor:
            epoch, before = map(int, cursor.split(":"))
            if epoch != validity:
                raise ProviderError(409, "UIDVALIDITY changed. Restart inventory.")
        args = [None, "ALL"]
        if query:
            if not query.isascii() or any(ord(c) < 32 for c in query):
                raise ProviderError(400, "IMAP search needs printable ASCII")
            args = [None, "TEXT", '"' + query.replace("\\", "\\\\").replace('"', '\\"') + '"']
        typ, data = conn.uid("SEARCH", *args)
        if typ != "OK":
            raise RuntimeError("SEARCH failed")
        uids = sorted((int(x) for x in data[0].split() if int(x) < before), reverse=True)
        items = []
        for uid in uids[:limit]:
            typ, parts = conn.uid(
                "FETCH", str(uid), "(BODY.PEEK[HEADER.FIELDS (FROM TO SUBJECT DATE MESSAGE-ID)] FLAGS)"
            )
            if typ != "OK":
                raise RuntimeError("FETCH failed")
            head, raw = next(p for p in parts if isinstance(p, tuple))
            m = email.message_from_bytes(raw, policy=default)
            items.append(
                dict(
                    id=f"{validity}:{uid}",
                    flags=[x.decode() for x in imaplib.ParseFlags(head)],
                    **{k: str(m.get(k, "")) for k in ("from", "to", "subject", "date", "message-id")},
                )
            )
        return dict(
            items=items, next_page_token=f"{validity}:{uids[limit - 1]}" if len(uids) > limit else None
        )
