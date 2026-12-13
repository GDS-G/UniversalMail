"""Local single-owner stdio entrypoint for a trusted client with Docker access."""

from . import actions, calendar, gateway, transfer  # noqa: F401

if __name__ == "__main__":
    server, _ = gateway.build(local=True)
    server.run(transport="stdio")
