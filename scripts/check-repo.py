"""Repo gates that `claude plugin validate` does not cover.

Fails (exit 1) on any of:
- a manifest or MCP config that is not valid JSON, or is missing required fields
- skill or agent front matter that is missing, invalid, or names the wrong skill
- claude-directory/ breaking the Anthropic directory rules: no hooks, scripts or
  unknown manifest fields, and only Markdown, text, JSON, YAML and image files
- a relative Markdown link that points at a file that does not exist
"""

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "claude-directory"
errors: list[str] = []


def fail(message: str) -> None:
    errors.append(message)


def load_json(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"{path.relative_to(ROOT)}: invalid JSON ({exc})")
        return None


def check_manifests() -> None:
    required = {
        "plugin.json": ["name", "version", "description"],
        ".claude-plugin/plugin.json": ["name", "version", "description"],
        ".antigravity-plugin/plugin.json": ["name", "version", "description"],
        ".claude-plugin/marketplace.json": ["name", "owner", "plugins"],
        "claude-directory/.claude-plugin/plugin.json": ["name", "version", "description"],
    }
    for name, fields in required.items():
        data = load_json(ROOT / name)
        if isinstance(data, dict):
            for field in fields:
                if not data.get(field):
                    fail(f"{name}: missing required field '{field}'")
    for name in ("mcp.json", ".mcp.json", "mcp_config.json", "hooks/hooks.json", "hooks/codex.json"):
        if (ROOT / name).exists():
            load_json(ROOT / name)
    marketplace = load_json(ROOT / ".claude-plugin/marketplace.json")
    if isinstance(marketplace, dict):
        for plugin in marketplace.get("plugins", []):
            if not plugin.get("name") or not plugin.get("source"):
                fail(".claude-plugin/marketplace.json: every plugin needs name and source")


def front_matter(path: Path):
    text = path.read_text()
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        fail(f"{path.relative_to(ROOT)}: missing YAML front matter")
        return None
    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        fail(f"{path.relative_to(ROOT)}: front matter is not valid YAML ({exc})")
        return None
    if not isinstance(data, dict):
        fail(f"{path.relative_to(ROOT)}: front matter must be a mapping")
        return None
    return data


def check_front_matter() -> None:
    for base in (ROOT, DIRECTORY):
        for skill in sorted((base / "skills").glob("*/SKILL.md")):
            data = front_matter(skill)
            if data is None:
                continue
            if data.get("name") != skill.parent.name:
                fail(f"{skill.relative_to(ROOT)}: name '{data.get('name')}' must equal folder '{skill.parent.name}'")
            description = data.get("description")
            if not isinstance(description, str) or not description.strip():
                fail(f"{skill.relative_to(ROOT)}: description must be a non-empty string")
            elif len(description) > 1024:
                fail(f"{skill.relative_to(ROOT)}: description is over 1024 characters")
        for agent in sorted((base / "agents").glob("*.md")):
            data = front_matter(agent)
            if data is not None:
                for field in ("name", "description"):
                    if not data.get(field):
                        fail(f"{agent.relative_to(ROOT)}: front matter needs '{field}'")


def check_directory_rules() -> None:
    allowed_fields = {
        "name", "displayName", "version", "description", "author", "homepage",
        "repository", "license", "keywords", "privacyPolicyUrl",
    }
    manifest = load_json(DIRECTORY / ".claude-plugin/plugin.json")
    if isinstance(manifest, dict):
        for field in sorted(set(manifest) - allowed_fields):
            fail(f"claude-directory/.claude-plugin/plugin.json: field '{field}' is not allowed in the directory build")
    allowed_suffixes = {".md", ".txt", ".json", ".yaml", ".yml", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
    for name in ("hooks", "scripts", "rules"):
        if (DIRECTORY / name).exists():
            fail(f"claude-directory/{name}/ must not exist")
    mcp = load_json(DIRECTORY / ".mcp.json")
    if isinstance(mcp, dict):
        for server_name, server in mcp.get("mcpServers", mcp).items():
            if not isinstance(server, dict) or "command" in server or not str(server.get("url", "")).startswith("https://"):
                fail(f"claude-directory/.mcp.json: server '{server_name}' must be a remote https server, not a local command")
    for file in sorted(DIRECTORY.rglob("*")):
        if not file.is_file():
            continue
        relative = file.relative_to(ROOT)
        if file.suffix.lower() not in allowed_suffixes and file.name != "LICENSE":
            fail(f"{relative}: file type not accepted by the directory")
        if file.stat().st_mode & 0o111:
            fail(f"{relative}: must not be executable")


LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def check_markdown_links() -> None:
    for file in sorted(ROOT.rglob("*.md")):
        if ".git" in file.relative_to(ROOT).parts:
            continue
        text = re.sub(r"```.*?```", "", file.read_text(), flags=re.DOTALL)
        text = re.sub(r"`[^`\n]*`", "", text)
        for target in LINK.findall(text):
            if re.match(r"[a-z][a-z0-9+.-]*:|#", target):
                continue
            path = target.split("#", 1)[0]
            if path and not (file.parent / path).resolve().exists():
                fail(f"{file.relative_to(ROOT)}: broken link '{target}'")


check_manifests()
check_front_matter()
check_directory_rules()
check_markdown_links()
if errors:
    print("\n".join(f"error: {e}" for e in errors))
    sys.exit(1)
print("Repo checks passed")
