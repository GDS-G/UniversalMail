import asyncio
import os
import sys
import time
from unittest.mock import Mock
from urllib.parse import parse_qs, urlsplit

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from universalmail import actions, gateway, provider_http, vault


def seed(kind="gmail", email="owner@example.com"):
    return vault.add_account(
        "Demo", email, kind, {"scopes": [provider_http.CALENDAR[kind]], "refresh_token": "never-return"}
    )


def rpc(client, token, method="tools/list", params=None, **kwargs):
    return client.post(
        "/mcp",
        headers={
            "authorization": "Bearer " + token,
            "accept": "application/json, text/event-stream",
            **kwargs,
        },
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
    )


def call(client, token, name, **arguments):
    return rpc(client, token, "tools/call", {"name": name, "arguments": arguments}).json()["result"]


def test_auth_and_schema(client, headers):
    one = seed()
    two = seed("outlook", "second@example.com")
    assert client.post("/setup/grants", json={"account_ids": [one]}).status_code == 401
    assert rpc(client, headers["X-API-Key"]).status_code == 401
    result = client.post("/setup/grants", headers=headers, json={"account_ids": [one]}).json()
    token = result["token"]
    assert token not in client.get("/setup/grants", headers=headers).text
    assert rpc(client, token, origin="https://example.org").status_code == 403
    assert rpc(client, token, host="elsewhere").status_code == 403
    assert (
        rpc(
            client,
            token,
            "initialize",
            dict(protocolVersion="2025-06-18", capabilities={}, clientInfo=dict(name="test", version="1")),
        ).json()["result"]["serverInfo"]["name"]
        == "UniversalMail"
    )
    tools = {t["name"]: t for t in rpc(client, token).json()["result"]["tools"]}
    assert set(tools) == set(gateway.registry)
    assert tools["read_mail"]["annotations"]["readOnlyHint"]
    assert tools["send_mail"]["annotations"]["destructiveHint"]
    assert "message" in tools["send_mail"]["inputSchema"]["required"]
    result1 = call(client, token, "list_accounts")
    assert one in str(result1) and two not in str(result1) and "never-return" not in str(result1)
    for name, data in [
        ("list_folders", dict(account_id=two)),
        ("change_mail", dict(account_id=one, message_ids=["id"], action="flag")),
        ("list_calendars", dict(account_id=one)),
        ("send_mail", dict(account_id=one, message=dict(to=["test@example.com"], subject="demo"))),
    ]:
        denied = call(client, token, name, **data)
        assert denied["isError"] and "outside this grant" in str(denied)
    assert client.delete("/setup/grants/" + result["id"], headers=headers).json()["revoked"]
    assert rpc(client, token).status_code == 401


def test_mcp_nonempty_and_expiry(client, headers, monkeypatch):
    one = seed()
    token = client.post("/setup/grants", headers=headers, json={"account_ids": [one]}).json()["token"]
    mock = Mock(return_value={"messages": [{"id": "demo"}]})
    monkeypatch.setattr(actions, "authorized", mock)
    output = call(client, token, "search_mail", account_id=one, query="hello")
    assert not output["isError"] and "demo" in str(output)
    assert mock.call_args.kwargs["params"]["q"] == "hello"
    with vault.connection() as con:
        con.execute("UPDATE grants SET expires=0")
    assert rpc(client, token).status_code == 401


def test_jwt_scope_and_claims(client, monkeypatch):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    one = seed()
    for k, v in dict(
        UM_ISSUER="https://issuer.example.com",
        UM_ACCOUNT_IDS=one,
        UM_OWNER_SUB="owner",
        UM_SCOPES="mail.read",
        UM_PUBLIC_KEY=key.public_key()
        .public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
        .decode(),
    ).items():
        monkeypatch.setenv(k, v)
    resource = "https://testserver/mcp"
    assert client.get("/.well-known/oauth-protected-resource/mcp").json()["resource"] == resource
    claims = dict(
        sub="owner",
        aud=resource,
        iss="https://issuer.example.com",
        iat=int(time.time()),
        exp=int(time.time()) + 120,
        scope="mail.read mail.send",
    )
    for change in (
        dict(exp=1),
        dict(iss="https://fake"),
        dict(sub="other"),
        dict(aud="other"),
        dict(scope="calendar.write"),
    ):
        assert rpc(client, jwt.encode({**claims, **change}, key, algorithm="RS256")).status_code == 401
    res = call(client, jwt.encode(claims, key, algorithm="RS256"), "list_accounts")
    assert one in str(res) and "mail.send" not in str(res)


def test_real_stdio_process(client, headers):
    ident = seed()

    async def run():
        config = StdioServerParameters(
            command=sys.executable,
            args=["-m", "universalmail.stdio"],
            env={k: v for k, v in os.environ.items() if k.startswith("UNIVERSALMAIL_")},
        )
        async with stdio_client(config) as streams, ClientSession(*streams) as session:
            await session.initialize()
            assert len((await session.list_tools()).tools) == len(gateway.registry)
            assert (await session.call_tool("list_accounts", {})).isError
            grant = client.post(
                "/setup/grants", headers=headers, json={"account_ids": [ident], "local_stdio": True}
            ).json()
            assert grant["token"] is None
            result = await session.call_tool("list_accounts", {})
            assert not result.isError and ident in result.content[0].text
            client.delete("/setup/grants/" + grant["id"], headers=headers)
            assert (await session.call_tool("list_accounts", {})).isError

    asyncio.run(asyncio.wait_for(run(), 30))


@pytest.mark.parametrize("kind", ["gmail", "outlook"])
def test_calendar_consent_is_optional(client, headers, kind):
    for enabled in [False, True]:
        url = client.post("/oauth/" + kind + "/start", headers=headers, json={"calendar": enabled}).json()[
            "authorization_url"
        ]
        assert (provider_http.CALENDAR[kind] in parse_qs(urlsplit(url).query)["scope"][0]) == enabled


def test_rest_integration(client, headers):
    assert client.post("/actions/list_accounts", json={}).status_code == 401
    assert client.post("/actions/list_accounts", json={}, headers=headers).json()["accounts"] == []
    assert client.get("/openapi.json").status_code == 200
    assert (
        client.post("/actions/list_accounts", headers=headers, json={"override": "test"}).status_code == 422
    )
    assert (
        client.post("/setup/grants", headers=headers, json={"account_ids": ["missing"]}).status_code == 404
    )
