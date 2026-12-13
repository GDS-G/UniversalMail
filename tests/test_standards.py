from unittest.mock import Mock

import pytest

from universalmail import provider_http, standards


def test_pop3_uidl_and_stls(client, headers, monkeypatch):
    mock = Mock()
    mock.uidl.return_value = (b"+OK", [b"1 first", b"2 second"], 0)
    mock.list.return_value = b"+OK 1 25"
    mock.retr.return_value = (b"+OK", [b"Subject: hello", b"", b"body"], 21)
    monkeypatch.setattr(standards.poplib, "POP3", lambda *a, **k: mock)
    monkeypatch.setattr(standards, "validate_mail_hostname", lambda *a: None)
    payload = dict(
        host="pop.example.com",
        name="test",
        username="user",
        password="test-pass",
        security="starttls",
        port=110,
        email="owner@example.com",
    )
    ident = client.post("/accounts/pop3", json=payload, headers=headers).json()["id"]
    result = client.post("/actions/pop3_inbox", json={"account_id": ident}, headers=headers)
    assert result.json()["items"] == ["second", "first"]
    result = client.post(
        "/actions/read_mail", json={"account_id": ident, "message_id": "first"}, headers=headers
    )
    assert result.json()["body"].strip() == "body"
    assert [c[0] for c in mock.method_calls[:3]] == ["stls", "user", "pass_"]
    mock.retr.assert_called_once_with(1)
    mock.dele.assert_not_called()


def test_caldav_report():
    data = b"""<d:multistatus xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
    <d:response><d:propstat><d:status>HTTP/1.1 200 OK</d:status>
    <d:prop><c:calendar-data>BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//test//EN
BEGIN:VEVENT
UID:123
SUMMARY:Meeting
DTSTART:20261211T140000Z
DTEND:20261211T150000Z
END:VEVENT
END:VCALENDAR
</c:calendar-data></d:prop></d:propstat></d:response></d:multistatus>"""
    result = standards.parse_report(data)
    assert result["items"][0]["SUMMARY"] == "Meeting" and not result["availability_verified"]
    with pytest.raises(provider_http.ProviderError):
        standards.parse_report(data.replace(b"200 OK", b"403 Forbidden"))


@pytest.mark.parametrize(
    "url", ["http://calendar.example.com", "https://localhost/", "https://u:p@calendar.example.com/"]
)
def test_caldav_target(url):
    with pytest.raises(ValueError):
        standards.target(url)
