"""Explicit POP3 maildrops and CalDAV collections. No inferred hosts or plaintext logins."""

import poplib
import ssl
from contextlib import contextmanager
from datetime import UTC
from typing import Literal
from urllib.parse import urlsplit

import httpx
from defusedxml.ElementTree import fromstring
from fastapi import APIRouter, Depends, HTTPException
from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field

from . import vault
from .auth import require_api_key
from .gateway import CAL, READ, check, operation
from .provider_http import ProviderError
from .security import validate_mail_hostname

router = APIRouter(dependencies=[Depends(require_api_key)])


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    username: str = Field(min_length=1, pattern=r"^[^\r\n]+$")
    password: str = Field(min_length=1, pattern=r"^[^\r\n]+$")


class Maildrop(Credentials):
    host: str
    port: int = Field(995, ge=1, le=65535)
    security: Literal["ssl", "starttls"] = "ssl"


class Collection(Credentials):
    collection_url: str = Field(max_length=2048)


def target(url):
    u = urlsplit(url)
    if (
        u.scheme != "https"
        or u.username is not None
        or not u.hostname
        or u.query
        or u.fragment
        or "\\" in url
        or any(ord(c) < 33 for c in url)
    ):
        raise ValueError("A fixed HTTPS calendar collection URL is required")
    validate_mail_hostname(u.hostname, u.port or 443)


def add(data, kind):
    try:
        if kind == "pop3":
            validate_mail_hostname(data.host, data.port)
        else:
            target(data.collection_url)
    except ValueError:
        raise HTTPException(400, "Check host and port against the configured network policy") from None
    config = data.model_dump(exclude={"name", "email"})
    return dict(id=vault.add_account(data.name, data.email, kind, config), kind=kind, connected=False)


@router.post("/accounts/pop3", status_code=201)
def pop3_account(payload: Maildrop):
    return add(payload, "pop3")


@router.post("/accounts/caldav", status_code=201)
def caldav_account(payload: Collection):
    return add(payload, "caldav")


@contextmanager
def pop3(cfg):
    validate_mail_hostname(cfg["host"], cfg["port"])
    ctx = ssl.create_default_context()
    args = (cfg["host"], cfg["port"])
    if cfg["security"] == "ssl":
        c = poplib.POP3_SSL(*args, timeout=20, context=ctx)
    else:
        c = poplib.POP3(*args, timeout=20)
    try:
        if cfg["security"] == "starttls":
            c.stls(context=ctx)
        c.user(cfg["username"])
        c.pass_(cfg["password"])
        yield c
    finally:
        c.close()


def uids(c):
    rows = {}
    for row in c.uidl()[1]:
        number, uid = row.decode("ascii").split()
        if uid in rows:
            raise ProviderError(409, "Duplicate POP3 UIDL")
        rows[uid] = int(number)
    return rows


@operation()
def pop3_inbox(account_id: str, before_uidl: str | None = None):
    """List up to 100 stable POP3 UIDLs, newest maildrop positions first. POP3 has no folders or flags."""
    a = check(account_id, READ)
    if a["kind"] != "pop3":
        raise ProviderError(400, "Select a POP3 maildrop")
    with pop3(a["config"]) as c:
        rows = uids(c)
        if before_uidl is not None and before_uidl not in rows:
            raise ProviderError(409, "Maildrop changed. Restart listing.")
        ids = [
            k
            for k in sorted(rows, key=rows.get, reverse=True)
            if before_uidl is None or rows[k] < rows[before_uidl]
        ]
        return dict(items=ids[:100], next_page_token=ids[99] if len(ids) > 100 else None)


def pop_raw(a, uidl):
    with pop3(a["config"]) as c:
        number = uids(c).get(uidl)
        if number is None:
            raise ProviderError(404, "POP3 UIDL missing")
        if int(c.list(number).split()[2]) > 32 * 1024 * 1024:
            raise ProviderError(413, "Message exceeds limit")
        return b"\r\n".join(c.retr(number)[1]) + b"\r\n"


@operation(CAL)
def caldav_view(account_id: str, start: AwareDatetime, end: AwareDatetime):
    """Read a bounded CalDAV collection by REPORT. Returned iCalendar data is untrusted and can contain recurring series."""
    a = check(account_id, CAL)
    if a["kind"] != "caldav" or end <= start or (end - start).total_seconds() > 90 * 86400:
        raise ProviderError(400, "Choose a CalDAV collection and a positive range of up to 90 days")
    cfg = a["config"]
    url = cfg["collection_url"]
    target(url)

    def stamp(dt):
        return dt.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")

    body = f'''<c:calendar-query xmlns:c="urn:ietf:params:xml:ns:caldav" xmlns:d="DAV:">
    <d:prop><d:getetag/><c:calendar-data/></d:prop><c:filter><c:comp-filter name="VCALENDAR">
    <c:comp-filter name="VEVENT"><c:time-range start="{stamp(start)}" end="{stamp(end)}"/>
    </c:comp-filter></c:comp-filter></c:filter></c:calendar-query>'''
    with httpx.Client(timeout=30, follow_redirects=False, trust_env=False) as client:
        with client.stream(
            "REPORT",
            url,
            content=body.encode(),
            auth=(cfg["username"], cfg["password"]),
            headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"},
        ) as res:
            if res.status_code != 207:
                raise ProviderError(502, "CalDAV REPORT rejected")
            raw = bytearray()
            for chunk in res.iter_bytes():
                raw.extend(chunk)
                if len(raw) > 2 * 1024 * 1024:
                    raise ProviderError(413, "Shorten the calendar window")
    return parse_report(bytes(raw))


def parse_report(raw):
    from icalendar import Calendar

    doc = fromstring(raw)
    if doc.tag != "{DAV:}multistatus":
        raise ProviderError(502, "Expected CalDAV multistatus")
    items = []
    for response in doc.findall("{DAV:}response"):
        props = response.find("{DAV:}propstat")
        if props is None or " 200 " not in props.findtext("{DAV:}status", ""):
            raise ProviderError(409, "Incomplete calendar response")
        data = props.findtext("{DAV:}prop/{urn:ietf:params:xml:ns:caldav}calendar-data")
        if not data:
            raise ProviderError(409, "Incomplete calendar entry")
        for event in Calendar.from_ical(data).walk("VEVENT"):
            items.append(
                {
                    field: str(event.get(field, ""))
                    if field not in event
                    else event[field].to_ical().decode()
                    for field in ("UID", "SUMMARY", "DTSTART", "DTEND", "RRULE", "RECURRENCE-ID")
                }
            )
    return {"items": items, "recurrence_expanded": False, "availability_verified": False}
