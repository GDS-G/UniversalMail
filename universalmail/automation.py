"""Opt-in, owner-only fixed replies. No instruction parsing or AI authority from mail."""

import asyncio
import base64
import json
import re
import time
from email.utils import getaddresses
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from . import native_providers as native
from . import vault
from .actions import parse
from .auth import require_api_key
from .mime import compose_message
from .provider_http import authorized
from .security import decrypt_secret, encrypt_secret

router = APIRouter(prefix="/automation", dependencies=[Depends(require_api_key)])


class Rule(BaseModel):
    model_config = ConfigDict(extra="forbid")
    account_id: str
    sender: EmailStr
    exact_subject: str = Field(min_length=1, max_length=250, pattern=r"^[^\r\n]+$")
    response: str = Field(min_length=1, max_length=5000)
    mode: Literal["draft", "send"] = "draft"
    hours: int = Field(default=24, ge=1, le=168)
    authorize_fixed_recipient_send: bool = False


def init(con):
    con.execute("""CREATE TABLE IF NOT EXISTS rules(
        id TEXT PRIMARY KEY,account_id TEXT,configuration TEXT,since INTEGER,expires INTEGER,enabled INTEGER)""")
    con.execute("""CREATE TABLE IF NOT EXISTS attempts(
        fingerprint TEXT PRIMARY KEY,rule_id TEXT,ts INTEGER,status TEXT)""")


@router.post("/rules")
def create(rule: Rule):
    a = vault.get_account(rule.account_id)
    if not a or a["kind"] not in ("gmail", "outlook"):
        raise HTTPException(400, "A connected native mailbox is required")
    if rule.mode == "send" and not rule.authorize_fixed_recipient_send:
        raise HTTPException(400, "Explicit fixed-recipient authorization required")
    if rule.sender.lower() == a["email"].lower():
        raise HTTPException(400, "Self replies are disabled")
    ident = uuid4().hex
    now = int(time.time()) + 1
    with vault.connection() as con:
        init(con)
        con.execute("BEGIN IMMEDIATE")
        if con.execute(
            "SELECT 1 FROM rules WHERE account_id=? AND enabled=1 AND expires>?", (a["id"], now)
        ).fetchone():
            raise HTTPException(409, "Stop the current rule first")
        con.execute(
            "INSERT INTO rules VALUES (?,?,?,?,?,1)",
            (ident, a["id"], encrypt_secret(rule.model_dump_json()), now, now + 3600 * rule.hours),
        )
        con.commit()
    return dict(id=ident, mode=rule.mode, since=now, expires=now + 3600 * rule.hours)


@router.get("/rules")
def rules():
    with vault.connection() as con:
        init(con)
        return [
            dict(
                id=i,
                rule=json.loads(decrypt_secret(data)),
                expires=end,
                active=bool(on and end > time.time()),
            )
            for i, data, end, on in con.execute("SELECT id,configuration,expires,enabled FROM rules")
        ]


@router.delete("/rules/{rule_id}")
def stop(rule_id: str):
    with vault.connection() as con:
        init(con)
        return dict(
            stopped=bool(con.execute("UPDATE rules SET enabled=0 WHERE id=?", (rule_id,)).rowcount),
            in_flight_may_finish=True,
        )


@router.get("/activity")
def activity():
    with vault.connection() as con:
        init(con)
        return [
            dict(rule_id=i, ts=t, status=s)
            for i, t, s in con.execute(
                "SELECT rule_id,ts,status FROM attempts ORDER BY rowid DESC LIMIT 200"
            )
        ]


def eligible(m, rule):
    if m.defects or any(
        x in m
        for x in (
            "List-Id",
            "List-Unsubscribe",
            "Precedence",
            "Auto-Submitted",
            "X-Auto-Response-Suppress",
            "Resent-From",
            "X-Autoreply",
            "X-Autorespond",
        )
    ):
        return False
    if len(m.get_all("Subject", [])) != 1 or str(m["Subject"]) != rule.exact_subject:
        return False
    if len(m.get_all("Message-ID", [])) != 1 or not re.fullmatch(
        r"<[^\s<>]+@[^\s<>]+>", str(m["Message-ID"])
    ):
        return False
    for header in ("From", "Reply-To", "Sender"):
        if header != "From" and header not in m:
            continue
        addresses = getaddresses(m.get_all(header, []))
        if len(addresses) != 1 or addresses[0][1].casefold() != rule.sender.casefold():
            return False
    return True


def claim(ident, fingerprint):
    now = int(time.time())
    with vault.connection() as con:
        con.execute("BEGIN IMMEDIATE")
        if not con.execute(
            "SELECT 1 FROM rules WHERE id=? AND enabled=1 AND since<=? AND expires>?", (ident, now, now)
        ).fetchone():
            return False
        if con.execute(
            "SELECT 1 FROM attempts WHERE rule_id=? AND ts>? AND status!='SKIPPED'", (ident, now - 86400)
        ).fetchone():
            return False
        result = con.execute(
            "INSERT OR IGNORE INTO attempts VALUES (?,?,?,'RESERVED')", (fingerprint, ident, now)
        )
        con.commit()
        return bool(result.rowcount)


def process(ident, rule, a, mid, since):
    marker = vault.digest(a["id"] + "|" + mid)
    with vault.connection() as con:
        if con.execute("SELECT 1 FROM attempts WHERE fingerprint=?", (marker,)).fetchone():
            return
    item = native.message(a, mid)
    if a["kind"] == "gmail":
        if "INBOX" not in item["labelIds"]:
            return
        old = int(item["internalDate"]) < since * 1000
    else:
        from datetime import datetime

        old = datetime.fromisoformat(item["receivedDateTime"]).timestamp() < since
    if old or not eligible(msg := parse(native.raw(a, mid)), rule):
        with vault.connection() as con:
            con.execute(
                "INSERT OR IGNORE INTO attempts VALUES (?,?,?,'SKIPPED')", (marker, ident, int(time.time()))
            )
        return
    raw, _ = compose_message(
        a["email"],
        [str(rule.sender)],
        "Re: " + rule.exact_subject,
        rule.response,
        in_reply_to=str(msg["Message-ID"]),
        references=str(msg["Message-ID"]),
        automated=True,
    )
    if not claim(ident, marker):
        return
    sending = rule.mode == "send"
    try:
        if a["kind"] == "gmail":
            message = {"threadId": item["threadId"], "raw": base64.urlsafe_b64encode(raw).decode()}
            authorized(
                a,
                "POST",
                native.GMAIL + ("/messages/send" if sending else "/drafts"),
                json_body=message if sending else {"message": message},
            )
        else:
            authorized(
                a,
                "POST",
                native.GRAPH + ("/sendMail" if sending else "/messages"),
                data=base64.b64encode(raw),
                headers={"Content-Type": "text/plain"},
            )
        status = "SUBMITTED" if sending else "DRAFTED"
    except Exception:
        status = "UNKNOWN"
    with vault.connection() as con:
        con.execute("UPDATE attempts SET status=? WHERE fingerprint=?", (status, marker))
        if status == "UNKNOWN":
            con.execute("UPDATE rules SET enabled=0 WHERE id=?", (ident,))
    return True


def poll():
    with vault.connection() as con:
        init(con)
        rows = con.execute(
            """SELECT id,configuration,since FROM rules
            WHERE enabled=1 AND since<=? AND expires>? AND NOT EXISTS
            (SELECT 1 FROM attempts WHERE rule_id=rules.id AND status!='SKIPPED' AND ts>?)""",
            (time.time(), time.time(), time.time() - 86400),
        ).fetchall()
    for ident, data, since in rows:
        try:
            rule = Rule.model_validate_json(decrypt_secret(data))
            a = vault.get_account(rule.account_id)
            for item in native.messages(a, "INBOX", 25)["items"]:
                if process(ident, rule, a, item["id"], since):
                    break
        except Exception:
            with vault.connection() as con:
                con.execute(
                    "INSERT INTO attempts VALUES (?,?,?,'PAUSED_ERROR')",
                    (uuid4().hex, ident, int(time.time())),
                )
                con.execute("UPDATE rules SET enabled=0 WHERE id=?", (ident,))


async def worker(stop_event):
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=60)
        except asyncio.TimeoutError:
            await asyncio.to_thread(poll)
