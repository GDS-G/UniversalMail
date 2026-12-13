"""Run with python -m scripts.test_mcp_loopback. Uses disposable fixtures and a loopback-only server."""

import asyncio
import os
import secrets
import socket
import subprocess
import sys
import tempfile

import httpx
from cryptography.fernet import Fernet
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from universalmail import vault


async def run():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    origin = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as d:
        os.environ.update(
            UNIVERSALMAIL_DB_PATH=d + "/testing.db",
            UNIVERSALMAIL_API_KEY=secrets.token_urlsafe(44),
            UNIVERSALMAIL_MASTER_KEY=Fernet.generate_key().decode(),
            UNIVERSALMAIL_ALLOW_INSECURE_LOCALHOST="true",
            UNIVERSALMAIL_PUBLIC_URL=origin,
        )
        a = vault.add_account("Fixture", "fixture@example.com", "gmail", {})
        b = vault.add_account("Other", "unrelated@example.com", "outlook", {})
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "universalmail.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--no-access-log",
            ]
        )
        try:
            headers = {"X-API-Key": os.environ["UNIVERSALMAIL_API_KEY"]}
            async with httpx.AsyncClient(
                trust_env=False, base_url=origin, headers=headers
            ) as admin:
                for _ in range(120):
                    try:
                        r = await admin.get("/health")
                        assert r.json()["version"] == "0.6.0"
                        break
                    except httpx.ConnectError:
                        await asyncio.sleep(0.1)
                grant = (
                    await admin.post("/setup/grants", json={"account_ids": [a]})
                ).json()
                async with httpx.AsyncClient(
                    trust_env=False,
                    headers={"Authorization": "Bearer " + grant["token"]},
                ) as client:
                    async with (
                        streamable_http_client(origin + "/mcp", http_client=client) as (
                            read,
                            write,
                            _,
                        ),
                        ClientSession(read, write) as session,
                    ):
                        await session.initialize()
                        tools = (await session.list_tools()).tools
                        print("Discovered", len(tools))
                        result = await session.call_tool("list_accounts", {})
                        assert (
                            not result.isError
                            and a in result.content[0].text
                            and b not in result.content[0].text
                        )
                        denied = await session.call_tool(
                            "read_mail", {"account_id": b, "message_id": "fixture"}
                        )
                        assert denied.isError
                await admin.delete("/setup/grants/" + grant["id"])
                assert (
                    await admin.post(
                        "/mcp", headers={"Authorization": "Bearer " + grant["token"]}
                    )
                ).status_code == 401
                print("Loopback client/server, isolation, revocation passed")
        finally:
            process.terminate()
            process.wait(timeout=20)


asyncio.run(run())
