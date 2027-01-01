"""Repo gates that `claude plugin validate` does not cover.

Fails (exit 1) on any of:
- a manifest or MCP config that is not valid JSON, or is missing required fields
- skill or agent front matter that is missing, invalid, or names the wrong skill
- claude-directory/ breaking the Anthropic directory rules: no hooks, scripts or
  unknown manifest fields, and only Markdown, text, JSON, YAML and image files
- a relative Markdown link that points at a file that does not exist
- Cursor plugin package failing the vendored Cursor schema or component checks
- Cursor-only paths leaking into claude-directory/ or the OpenAI ZIP
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional
from zipfile import ZipFile

import yaml
from jsonschema import Draft7Validator

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "claude-directory"
# Vendored from https://github.com/cursor/plugins/blob/cdc384e8db8b16cd19717e2d12ed5597c10eaeeb/schemas/plugin.schema.json
CURSOR_SCHEMA = ROOT / "scripts/vendor/cursor-plugin.schema.json"
CURSOR_MANIFEST = ROOT / ".cursor-plugin/plugin.json"
CURSOR_MCP = ROOT / "integrations/cursor/mcp.json"
CURSOR_NAME_PATTERN = re.compile(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$")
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
        ".cursor-plugin/plugin.json": [
            "name",
            "version",
            "description",
            "displayName",
            "publisher",
            "logo",
            "rules",
            "agents",
            "mcpServers",
        ],
        ".claude-plugin/marketplace.json": ["name", "owner", "plugins"],
        "claude-directory/.claude-plugin/plugin.json": ["name", "version", "description"],
    }
    for name, fields in required.items():
        data = load_json(ROOT / name)
        if isinstance(data, dict):
            for field in fields:
                if not data.get(field):
                    fail(f"{name}: missing required field '{field}'")
    for name in (
        "mcp.json",
        ".mcp.json",
        "mcp_config.json",
        "hooks/hooks.json",
        "hooks/codex.json",
        "integrations/cursor/mcp.json",
    ):
        if (ROOT / name).exists():
            load_json(ROOT / name)
    if (ROOT / "integrations/cursor/hooks.json").exists():
        fail("integrations/cursor/hooks.json must not exist (Cursor hook Windows path unconfirmed)")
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


def agent_body(path: Path) -> Optional[str]:
    text = path.read_text()
    match = re.match(r"---\n.*?\n---\n(.*)\Z", text, re.DOTALL)
    if not match:
        fail(f"{path.relative_to(ROOT)}: missing YAML front matter")
        return None
    return match.group(1).strip()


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
    for name in ("hooks", "scripts", "rules", ".cursor-plugin"):
        if (DIRECTORY / name).exists():
            fail(f"claude-directory/{name}/ must not exist")
    if (DIRECTORY / "integrations" / "cursor").exists():
        fail("claude-directory/integrations/cursor/ must not exist")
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
        parts = {part.lower() for part in relative.parts}
        if "cursor" in parts or ".cursor-plugin" in relative.parts:
            fail(f"{relative}: Cursor-only path must not appear in claude-directory/")


def is_safe_relative_path(value: str) -> bool:
    if not isinstance(value, str) or not value:
        return False
    if value.startswith(("http://", "https://")):
        return True
    if Path(value).is_absolute():
        return False
    normalized = Path(value.replace("\\", "/")).as_posix()
    return not normalized.startswith("../") and normalized != ".." and "/../" not in f"/{normalized}/"


def extract_path_values(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        paths: list[str] = []
        for entry in value:
            paths.extend(extract_path_values(entry))
        return paths
    if isinstance(value, dict):
        paths = []
        for key in ("path", "file"):
            if isinstance(value.get(key), str):
                paths.append(value[key])
        return paths
    return []


def check_cursor_package() -> None:
    if not CURSOR_MANIFEST.exists():
        fail(".cursor-plugin/plugin.json: missing")
        return
    if not CURSOR_SCHEMA.exists():
        fail(f"{CURSOR_SCHEMA.relative_to(ROOT)}: missing vendored Cursor schema")
        return

    manifest = load_json(CURSOR_MANIFEST)
    schema = load_json(CURSOR_SCHEMA)
    if not isinstance(manifest, dict) or not isinstance(schema, dict):
        return

    validator = Draft7Validator(schema)
    for error in sorted(validator.iter_errors(manifest), key=lambda e: list(e.path)):
        path = ".".join(str(part) for part in error.path) or "(root)"
        fail(f".cursor-plugin/plugin.json: schema validation failed at {path}: {error.message}")

    name = manifest.get("name")
    if not isinstance(name, str) or not CURSOR_NAME_PATTERN.fullmatch(name):
        fail(".cursor-plugin/plugin.json: name must match ^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$")

    author = manifest.get("author")
    if isinstance(author, dict) and "url" in author:
        fail(".cursor-plugin/plugin.json: author.url is not allowed by the Cursor schema")

    if "hooks" in manifest:
        fail(".cursor-plugin/plugin.json: hooks field is not allowed until a Cursor-documented Windows-safe hook is proven")

    for field in ("logo", "rules", "agents", "skills", "commands", "mcpServers"):
        for value in extract_path_values(manifest.get(field)):
            if not is_safe_relative_path(value):
                fail(f".cursor-plugin/plugin.json: {field} path '{value}' must be relative with no '..'")
                continue
            if value.startswith(("http://", "https://")):
                continue
            target = (ROOT / value).resolve()
            try:
                target.relative_to(ROOT.resolve())
            except ValueError:
                fail(f".cursor-plugin/plugin.json: {field} path '{value}' escapes the package root")
                continue
            if not (ROOT / value).exists():
                fail(f".cursor-plugin/plugin.json: {field} references missing path '{value}'")

    logo = manifest.get("logo")
    if isinstance(logo, str) and not logo.startswith(("http://", "https://")):
        logo_path = ROOT / logo
        if not logo_path.is_file():
            fail(f".cursor-plugin/plugin.json: logo file '{logo}' does not exist")

    rules_dir = ROOT / "integrations/cursor/rules"
    for rule in sorted(rules_dir.glob("*.mdc")) + sorted(rules_dir.glob("*.md")) + sorted(rules_dir.glob("*.markdown")):
        data = front_matter(rule)
        if data is not None and not data.get("description"):
            fail(f"{rule.relative_to(ROOT)}: rule front matter needs 'description'")

    agents_dir = ROOT / "integrations/cursor/agents"
    for agent in sorted(agents_dir.glob("*.md")) + sorted(agents_dir.glob("*.mdc")) + sorted(agents_dir.glob("*.markdown")):
        data = front_matter(agent)
        if data is not None:
            for field in ("name", "description"):
                if not data.get(field):
                    fail(f"{agent.relative_to(ROOT)}: front matter needs '{field}'")

    shared_agent = ROOT / "agents/artfct-librarian.md"
    cursor_agent = agents_dir / "artfct-librarian.md"
    if shared_agent.exists() and cursor_agent.exists():
        shared_body = agent_body(shared_agent)
        cursor_body = agent_body(cursor_agent)
        if shared_body is not None and cursor_body is not None and shared_body != cursor_body:
            fail("integrations/cursor/agents/artfct-librarian.md: body must match agents/artfct-librarian.md")
        cursor_data = front_matter(cursor_agent)
        if isinstance(cursor_data, dict) and cursor_data.get("readonly") is not True:
            fail("integrations/cursor/agents/artfct-librarian.md: readonly must be true")

    for skill in sorted((ROOT / "skills").glob("*/SKILL.md")):
        data = front_matter(skill)
        if data is None:
            continue
        for field in ("name", "description"):
            if not data.get(field):
                fail(f"{skill.relative_to(ROOT)}: front matter needs '{field}'")

    mcp = load_json(CURSOR_MCP)
    if isinstance(mcp, dict):
        servers = mcp.get("mcpServers")
        if not isinstance(servers, dict) or "artfct" not in servers:
            fail("integrations/cursor/mcp.json: expected mcpServers.artfct")
        else:
            server = servers["artfct"]
            if not isinstance(server, dict):
                fail("integrations/cursor/mcp.json: artfct server must be an object")
            elif server.get("url") != "https://artfct.dev/mcp":
                fail("integrations/cursor/mcp.json: artfct.url must be https://artfct.dev/mcp")
            elif "type" in server:
                fail("integrations/cursor/mcp.json: omit type for Cursor remote MCP (url-only per Cursor docs)")
            elif set(server) - {"url", "headers", "auth"}:
                fail(f"integrations/cursor/mcp.json: unexpected fields {sorted(set(server) - {'url', 'headers', 'auth'})}")


def check_publish_consent() -> None:
    """Catch instructions that bypass consent, including old client defaults."""
    for root in (ROOT, DIRECTORY):
        skills = root / "skills"
        policy = (skills / "artfct-publish/SKILL.md").read_text()
        for phrase in ("legacy `always`", "as `ask`", "wait for approval", "`never`: do not offer"):
            if phrase not in policy:
                fail(f"{skills}: missing save consent guidance for {phrase}")
        for name in ("presentation", "artfct-handoff", "artfct-team-wiki",
                     "artfct-announcements", "artfct-kanban"):
            if "`artfct-publish`" not in (skills / name / "SKILL.md").read_text():
                fail(f"{skills / name}: missing publishing policy reference")
        deck = (skills / "presentation/SKILL.md").read_text()
        if not 0 <= deck.find("**Check consent.**") < deck.find("**Find an existing deck.**"):
            fail(f"{skills}: check publication consent before offering to update a deck")
        onboarding = (skills / "onboard/SKILL.md").read_text()
        if "Only when you reach a pending `ask_save_preference` step" not in onboarding:
            fail(f"{skills}: only offer save choices during the pending onboarding step")
        for path in skills.glob("*/SKILL.md"):
            text = path.read_text()
            if "`base_version`" in text or path.parent.name in {
                "artfct-kanban", "artfct-team-wiki", "artfct-announcements",
                "artfct-templates", "artfct-data", "artfct-publish",
                "artfct-collaborate", "artfct-context-post", "artfct-team-doc",
                "artfct-handoff", "artfct-handoffs",
            }:
                for phrase in ("or retry, call `get_artifact` without `version`",
                               "artifact ID and current `sharing`", "stop and ask again"):
                    if phrase not in text:
                        fail(f"{path}: missing audience check for {phrase}")
            if re.search(r"`always`:\s*publish|publish it, then tell|save_memory_note|built-in artifact feature",
                         text, re.IGNORECASE):
                fail(f"{path}: obsolete publishing or onboarding instruction")


def check_openai_zip() -> None:
    with tempfile.TemporaryDirectory() as temp:
        zip_path = Path(temp) / "artfct-openai.zip"
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/package-openai.py"), str(zip_path)],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            fail(f"scripts/package-openai.py failed while checking Cursor exclusions: {result.stderr.strip()}")
            return
        with ZipFile(zip_path) as archive:
            for skill in (ROOT / "skills").glob("*/SKILL.md"):
                path = skill.relative_to(ROOT).as_posix()
                if path not in archive.namelist() or archive.read(path) != skill.read_bytes():
                    fail(f"OpenAI ZIP has missing or outdated skill: {path}")
            for name in archive.namelist():
                lowered = name.lower()
                if ".cursor-plugin" in lowered or "integrations/cursor" in lowered:
                    fail(f"OpenAI ZIP contains Cursor-only path '{name}'")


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
check_cursor_package()
check_publish_consent()
check_openai_zip()
check_markdown_links()
if errors:
    print("\n".join(f"error: {e}" for e in errors))
    sys.exit(1)
print("Repo checks passed")
