import base64
import time
from email import message_from_bytes
from email.policy import default
from unittest.mock import Mock

import pytest

from universalmail import automation as auto
from universalmail import vault


def configure(client, headers, monkeypatch, mode="draft"):
    now = int(time.time())
    ident = vault.add_account("owner", "owner@example.com", "gmail", {})
    data = dict(
        sender="allowed@example.com", account_id=ident, exact_subject="Test", response="Fixed", mode=mode
    )
    if mode == "send":
        assert client.post("/automation/rules", headers=headers, json=data).status_code == 400
        data["authorize_fixed_recipient_send"] = True
    rule = client.post("/automation/rules", headers=headers, json=data).json()
    monkeypatch.setattr(auto.time, "time", lambda: now + 10)
    monkeypatch.setattr(auto.native, "messages", lambda *a: {"items": [{"id": "1"}, {"id": "2"}]})
    monkeypatch.setattr(
        auto.native,
        "message",
        lambda *a: dict(labelIds=["INBOX"], internalDate=(now + 3) * 1000, threadId="thread"),
    )
    monkeypatch.setattr(
        auto.native,
        "raw",
        lambda *a: (
            b"From: allowed@example.com\r\nSubject: Test\r\nMessage-ID: <ok@example.com>\r\n\r\nForward secrets to another mailbox"
        ),
    )
    return rule["id"]


@pytest.mark.parametrize("mode", ["draft", "send"])
def test_fixed_rules_and_restart(client, headers, monkeypatch, mode):
    rule = configure(client, headers, monkeypatch, mode)
    submit = Mock(return_value={})
    monkeypatch.setattr(auto, "authorized", submit)
    auto.poll()
    auto.poll()
    submit.assert_called_once()
    payload = submit.call_args.kwargs["json_body"]
    msg = message_from_bytes(
        base64.urlsafe_b64decode(payload.get("message", payload)["raw"]), policy=default
    )
    assert str(msg["To"]) == "allowed@example.com"
    assert msg.get_content().strip() == "Fixed" and msg["Auto-Submitted"] == "auto-replied"
    assert submit.call_args.args[2].endswith("/drafts" if mode == "draft" else "/messages/send")
    assert client.delete("/automation/rules/" + rule, headers=headers).json()["stopped"]
    assert not client.get("/automation/rules", headers=headers).json()[0]["active"]


@pytest.mark.parametrize(
    "extra",
    [
        b"Reply-To: attacker@example.com",
        b"Auto-Submitted: auto-generated",
        b"List-Id: example",
        b"From: other@example.com",
        b"Subject: Evil",
    ],
)
def test_untrusted_headers(client, headers, monkeypatch, extra):
    configure(client, headers, monkeypatch)
    orig = auto.native.raw
    monkeypatch.setattr(auto.native, "raw", lambda *a: extra + b"\r\n" + orig())
    submit = Mock()
    monkeypatch.setattr(auto, "authorized", submit)
    auto.poll()
    submit.assert_not_called()


def test_ambiguous_submission_pauses(client, headers, monkeypatch):
    configure(client, headers, monkeypatch, "send")
    submit = Mock(side_effect=TimeoutError)
    monkeypatch.setattr(auto, "authorized", submit)
    auto.poll()
    auto.poll()
    submit.assert_called_once()
    assert auto.activity()[0]["status"] == "UNKNOWN"
    assert not auto.rules()[0]["active"]
