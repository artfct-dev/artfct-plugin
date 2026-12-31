"""Build the OpenAI With MCP upload from the shared release sources."""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
ENDPOINT = "https://artfct.dev/mcp/chatgpt"
AUTH_SERVER_BASE = "https://artfct.dev"
AUTHORIZATION_URL = f"{AUTH_SERVER_BASE}/oauth/authorize"
TOKEN_URL = f"{AUTH_SERVER_BASE}/oauth/token"
REGISTRATION_URL = f"{AUTH_SERVER_BASE}/oauth/register"
REVOCATION_URL = f"{AUTH_SERVER_BASE}/oauth/revoke"
SCOPES_SUPPORTED = [
    "artifacts:delete",
    "artifacts:deploy",
    "artifacts:read",
    "collections:read",
    "collections:write",
    "comments:write",
    "data:read",
    "data:write",
    "email",
    "openid",
    "usage:read",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Path to a new ZIP file")
    args = parser.parse_args()

    manifest = json.loads((ROOT / "plugin.json").read_text())
    manifest["extensions"]["com.openai"].pop("hooks", None)
    mcp = json.loads((ROOT / "mcp.json").read_text())
    server = mcp["mcpServers"]["artfct"]
    server["url"] = ENDPOINT
    server["extensions"] = {
        "com.openai": {
            "auth": {
                "type": "mixed",
                "authorizationServerBase": AUTH_SERVER_BASE,
                "authorizationUrl": AUTHORIZATION_URL,
                "tokenUrl": TOKEN_URL,
                "registrationUrl": REGISTRATION_URL,
                "revocationUrl": REVOCATION_URL,
                "client": {"mode": "dcr"},
                "tokenEndpointAuthMethodsSupported": ["none"],
                "authorizationResponseIssParameterSupported": False,
                "oidcEnabled": False,
                "resource": ENDPOINT,
                "baseScopes": ["artifacts:read"],
                # The Portal requires explicit defaults with scopesSupported. Keep tool scopes opt-in.
                "defaultScopes": [],
                "scopesSupported": SCOPES_SUPPORTED,
            }
        }
    }

    with ZipFile(args.output, "x", ZIP_DEFLATED) as archive:
        archive.writestr("plugin.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        archive.writestr("mcp.json", json.dumps(mcp, indent=2) + "\n")
        archive.write(ROOT / "assets/artfct-logo.png", "assets/artfct-logo.png")
        archive.write(ROOT / "LICENSE", "LICENSE")
        for file in sorted((ROOT / "skills").rglob("*")):
            if file.is_file() and not any(part.startswith(".") for part in file.relative_to(ROOT).parts):
                archive.write(file, file.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
