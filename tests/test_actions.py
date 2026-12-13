import base64
import hashlib
from email import message_from_bytes
from email.policy import default
from unittest.mock import Mock

import pytest

from universalmail import (
    actions,
    calendar,
    gateway,
    imap_smtp,
    native_providers,
    provider_http,
    transfer,
    vault,
)
from universalmail.mime import compose_message


@pytest.fixture
def accounts():
    rows = [
        vault.add_account(kind, f"test{i}@example.com", kind, {"scopes": [provider_http.CALENDAR[kind]]})
        for i, kind in enumerate(["gmail", "outlook", "gmail"])
    ]
    token = gateway.access.set((set(rows), gateway.SCOPES))
    yield rows
    gateway.access.reset(token)


def test_inline_and_safe_html(accounts, monkeypatch):
    raw, _ = compose_message(
        "a@example.com",
        ["b@example.com"],
        "demo",
        "plain",
        '<b>ok</b><script>evil</script><img src="cid:test"><a href="javascript:evil">link</a>',
        attachments=[
            dict(filename="report.txt", content_base64="YWJj"),
            dict(filename="image.png", content_id="test", content_base64="eHl6"),
        ],
    )
    m = message_from_bytes(raw, policy=default)
    assert m.get_body(("plain",)).get_content().strip() == "plain"
    html = m.get_body(("html",)).get_content()
    assert "evil" not in html and "cid:test" in html and "<b>ok</b>" in html
    monkeypatch.setattr(actions.native, "raw", lambda a, i: raw)
    for a in accounts:
        item = actions.read_mail(a, "msg")
        assert len(item["attachments"]) == 2
        for att in item["attachments"]:
            result = actions.read_attachment(a, "msg", att["index"])
            assert hashlib.sha256(base64.b64decode(result["content_base64"])).hexdigest() == att["sha256"]


def test_report_is_not_a_move(accounts, monkeypatch):
    handler = Mock(return_value={"id": "response"})
    monkeypatch.setattr(actions, "authorized", handler)
    with pytest.raises(provider_http.ProviderError):
        actions.report_message(accounts[0], "msg", "phish")
    handler.assert_not_called()
    result = actions.report_message(accounts[1], "msg", "phish")
    assert result["report_acknowledged"] and not result["sender_allowlisted"]
    assert handler.call_args.args[2].endswith("/reportMessage")
    assert handler.call_args.kwargs["json_body"] == dict(ReportAction="phish", IsMessageMoveRequested=False)


def test_batch_partial_dedup(accounts, monkeypatch):
    handler = Mock(side_effect=[{}, dict(labelIds=["STARRED"]), RuntimeError("private")])
    monkeypatch.setattr(actions, "authorized", handler)
    result = actions.change_mail(accounts[0], ["1", "2", "1"], "flag")
    assert [x["status"] for x in result["items"]] == ["VERIFIED", "FAILED"]
    assert handler.call_count == 3 and "private" not in str(result)


def test_draft_conflict(accounts, monkeypatch):
    handler = Mock(return_value={"isDraft": True, "changeKey": "new"})
    monkeypatch.setattr(actions, "authorized", handler)
    with pytest.raises(provider_http.ProviderError):
        actions.send_draft(accounts[1], "d", "old")
    assert handler.call_count == 1
    assert actions.send_draft(accounts[1], "d", "new")["delivered"] == "unverified"
    assert handler.call_args.args[2].endswith("/d/send")


def test_search_and_thread(accounts, monkeypatch):
    handler = Mock(return_value={"id": "d"})
    monkeypatch.setattr(actions, "authorized", handler)
    monkeypatch.setattr(
        actions.native,
        "message",
        lambda *args: dict(
            threadId="t",
            payload=dict(
                headers=[
                    {"name": "From", "value": "contact@example.com"},
                    {"name": "Message-ID", "value": "<id@example.com>"},
                    {"name": "Subject", "value": "Topic"},
                ]
            ),
        ),
    )
    assert actions.prepare_reply(accounts[0], "m", "reply")["draft_id"] == "d"
    payload = handler.call_args.kwargs["json_body"]["message"]
    m = message_from_bytes(base64.urlsafe_b64decode(payload["raw"]), policy=default)
    assert (
        payload["threadId"] == "t"
        and m["In-Reply-To"] == "<id@example.com>"
        and m["To"] == "contact@example.com"
    )
    with pytest.raises(provider_http.ProviderError):
        actions.search_mail(accounts[1], cursor="https://other.example.com")
    handler.assert_called_once()


def test_imap_modes_and_validity(monkeypatch):
    cfg = dict(username="a", password="b", imap_security="ssl", imap_host="demo.example", imap_port=2048)
    conn = Mock()
    conn.capability.return_value = ("OK", [b"IMAP4rev1"])
    conn.select.return_value = ("OK", [b"1"])
    conn.response.return_value = ("UIDVALIDITY", [b"456"])
    conn.list.return_value = (
        "OK",
        [b'(\\HasNoChildren) "/" "INBOX"', b'() "/" ' + imap_smtp._imap_mailbox("台北").encode()],
    )
    monkeypatch.setattr(imap_smtp, "validate_mail_hostname", lambda *args: None)
    monkeypatch.setattr(imap_smtp.imaplib, "IMAP4_SSL", Mock(return_value=conn))
    assert imap_smtp.inventory(cfg)["items"][1]["name"] == "台北"
    with pytest.raises(provider_http.ProviderError):
        imap_smtp.raw_message(cfg, "INBOX", 2, 123)
    conn.uid.assert_not_called()
    conn.starttls.assert_not_called()


def test_dst_and_multiple_pages(accounts, monkeypatch, client, headers):
    handler = Mock(
        side_effect=[
            {
                "calendars": {
                    "primary": {"busy": [{"start": "2026-03-09T14:00:00Z", "end": "2026-03-09T14:30:00Z"}]}
                }
            },
            {"value": [], "@odata.nextLink": native_providers.GRAPH + "/calendar/calendarView?$skip=1"},
            {
                "value": [
                    {
                        "start": {"dateTime": "2026-03-09T14:30:00", "timeZone": "UTC"},
                        "end": {"dateTime": "2026-03-09T15:00:00", "timeZone": "UTC"},
                        "showAs": "tentative",
                    }
                ]
            },
        ]
    )
    monkeypatch.setattr(calendar, "authorized", handler)
    payload = dict(
        start="2026-03-08T00:00:00-06:00",
        end="2026-03-09T13:00:00-05:00",
        timezone="America/Chicago",
        calendars=[dict(account_id=i) for i in accounts[:2]],
    )
    response = client.post("/actions/suggest_times", json=payload, headers=headers)
    assert response.json()["slots"][0]["start"] == "2026-03-09T10:00:00-05:00"
    assert handler.call_count == 3
    payload["start"] = "2026-03-08T00:00:00"
    assert client.post("/actions/suggest_times", json=payload, headers=headers).status_code == 422


def test_cross_account_calendar_scope(accounts, client, headers):
    from test_gateway import call

    tok = client.post(
        "/setup/grants",
        headers=headers,
        json={"account_ids": accounts[:1], "scopes": ["mail.read", "calendar.read"]},
    ).json()["token"]
    result = call(
        client,
        tok,
        "suggest_times",
        start="2026-12-01T14:00:00Z",
        end="2026-12-02T14:00:00Z",
        timezone="UTC",
        calendars=[dict(account_id=i) for i in accounts[:2]],
    )
    assert result["isError"] and "outside this grant" in str(result)


@pytest.mark.parametrize("provider", [0, 1])
def test_event_and_rsvp(accounts, monkeypatch, provider):
    handler = Mock(return_value={"id": "e", "attendees": [dict(self=True, email="test0@example.com")]})
    monkeypatch.setattr(calendar, "authorized", handler)
    event = calendar.Event(
        start="2026-12-01T14:00:00Z",
        end="2026-12-01T14:30:00Z",
        title="Demo",
        attendees=["demo@example.com"],
    )
    result = calendar.save_event(accounts[provider], event)
    assert result["event_id"] == "e" and not result["notifications_verified"]
    assert "demo@example.com" in str(handler.call_args.kwargs)
    calendar.respond_invitation(accounts[provider], "e", "tentative")
    assert (
        ("tentativelyAccept" in handler.call_args.args[2])
        if provider
        else handler.call_args.kwargs["json_body"]["attendeesOmitted"]
    )


@pytest.mark.parametrize("mode", ["same", "different", "timeout"])
def test_duplicate_import_and_verification(accounts, monkeypatch, mode):
    a, b = accounts[0], accounts[2]
    raw = lambda acc, *args: b"original" if acc["id"] == a or mode == "same" else b"transformed"
    monkeypatch.setattr(actions, "original", raw)
    insert = Mock(return_value="destination", side_effect=TimeoutError if mode == "timeout" else None)
    monkeypatch.setattr(transfer, "insert", insert)
    monkeypatch.setattr(native_providers, "message", lambda *args: {"labelIds": ["INBOX"]})
    for _ in range(2):
        result = transfer.copy_original(a, "m", b)
        assert result["state"] == {"same": "BYTE_MATCH", "different": "MISMATCH", "timeout": "UNKNOWN"}[mode]
    insert.assert_called_once()
    monkeypatch.setattr(actions, "original", lambda *args: b"changed")
    trash = Mock()
    monkeypatch.setattr(transfer, "authorized", trash)
    with pytest.raises(provider_http.ProviderError):
        transfer.trash_verified_source(a, result["job_id"])
    trash.assert_not_called()


def test_outlook_draft_edit_guard(accounts, monkeypatch):
    handler = Mock(side_effect=[{"isDraft": False}, {"isDraft": True, "@odata.etag": "v1"}, {"id": "ok"}])
    monkeypatch.setattr(actions, "authorized", handler)
    message = actions.OutboundMessage(to=["customer@example.com"], subject="hi", text="new")
    with pytest.raises(provider_http.ProviderError):
        actions.save_draft(accounts[1], message, "draft")
    actions.save_draft(accounts[1], message, "draft")
    assert handler.call_args.kwargs["headers"]["If-Match"] == "v1"
    assert handler.call_args.kwargs["json_body"]["body"]["content"].strip() == "new"


def test_gmail_quote_preserves_cid_and_strips_tracking(accounts, monkeypatch):
    raw, _ = compose_message(
        "contact@example.com",
        ["a@example.com"],
        "Topic",
        "original",
        '<img src="cid:abc"><img src="https://example.com/tracker">',
        attachments=[dict(content_id="abc", filename="logo.png", content_base64="YWJj")],
    )
    handler = Mock(return_value={"id": "d"})
    monkeypatch.setattr(actions, "authorized", handler)
    monkeypatch.setattr(actions.native, "raw", lambda *a: raw)
    monkeypatch.setattr(
        actions.native,
        "message",
        lambda *a: dict(
            threadId="t",
            payload=dict(
                headers=[
                    {"name": "From", "value": "contact@example.com"},
                    {"name": "Message-ID", "value": "<id@example.com>"},
                    {"name": "Subject", "value": "Topic"},
                ]
            ),
        ),
    )
    actions.prepare_reply(accounts[0], "id", "hello", quote_history=True)
    m = message_from_bytes(
        base64.urlsafe_b64decode(handler.call_args.kwargs["json_body"]["message"]["raw"]), policy=default
    )
    assert "> original" in m.get_body(("plain",)).get_content()
    assert "tracker" not in m.get_body(("html",)).get_content()
    assert any(p["Content-ID"] == "<abc>" for p in m.walk())
