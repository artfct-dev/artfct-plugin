"""Build the Claude directory plugin in claude-directory/ from the shared sources.

The Claude plugin directory accepts only Markdown, text, JSON, YAML and images
from unverified organizations, no command hooks, and only the manifest fields
Claude Code reads. This writes a folder that meets those rules, so the repo
root keeps serving every other marketplace unchanged:

- skills/ and agents/ are copied; each starter file in a skill's assets/ that
  is not Markdown, JSON or a PNG becomes <file>.md holding its exact contents
  in one code block, and the skill gets a note saying so.
- no hooks, rules or scripts are copied.
- .claude-plugin/plugin.json drops fields the directory refuses.

Run with --check to fail when claude-directory/ is out of date.
"""

import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "claude-directory"
KEEP_AS_IS = {".md", ".json", ".png"}
DROPPED_MANIFEST_FIELDS = {"network"}
LANGUAGES = {".js": "js", ".css": "css", ".html": "html", ".svg": "svg"}
DIRECTORY_LINKS = {
    "privacyPolicyUrl": "https://artfct.dev/privacy",
    "supportUrl": "https://artfct.dev/support",
    "documentationUrl": "https://artfct.dev/docs",
    "termsOfServiceUrl": "https://artfct.dev/terms",
}
STARTER_NOTE = (
    "> **Starter files in this build.** Each starter file in `assets/` is stored as "
    "`<file>.md`, holding the file's exact contents in one code block. To use one, "
    "copy the code block's contents into a file with the original name (drop the "
    "`.md`), for example `assets/deck-starter/app.js.md` gives `app.js`.\n\n"
)

README = """# Artfct plugin for Claude

Connect Claude to [Artfct](https://artfct.dev), the shared library for what your team's AI tools make.

This folder is the build of the Artfct plugin for the Claude plugin directory. It is generated from the repository root by `scripts/build-claude-directory.py`; edit the sources at the root, not here.

## What you get

- **Browse the library.** Ask **Open my Artfct library** to search your workspace in an interactive panel, preview an artifact's text, or open it in Artfct.
- **Set up.** Run `/artfct:onboard`. Claude checks the connection, then asks once whether it may save what it makes to your team's library: always, ask first, or never.
- **Publish.** When you ask, or when your choice says so, Claude publishes what it makes and gives you a link.
- **Search.** Before research, a report or an analysis, Claude searches what the team already has and says which artifacts it used.
- **Collaborate.** Claude reads before it updates, so it never overwrites a teammate's newer version, and it can read and add comments.
- **Templates and formats.** Kanban boards, a team wiki, an announcement board, decision posts, memos and one-pagers, design handoffs and slide decks.

## What it connects to

One remote MCP server, `https://artfct.dev/mcp`, with OAuth sign-in. You never paste a password or a token. The plugin includes fourteen skills and the read-only Artfct Librarian agent. It runs no hooks or local code.

## Data

When you publish, Claude sends the artifact's files and title to your team's Artfct workspace, and you choose who can see it. When you search, it sends your search words and reads back the matching artifacts you are allowed to see. Your save choice (always, ask first or never) is stored in your Artfct account. Nothing else leaves your computer. See the [privacy policy](https://artfct.dev/privacy).

## Support

Email support@artfct.dev, or see the [support page](https://artfct.dev/support).

## License

MIT
"""


def fence_for(text: str) -> str:
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    return "`" * max(3, longest + 1)


def wrap_starter(source: Path, target: Path) -> None:
    text = source.read_text(encoding="utf-8")
    fence = fence_for(text)
    language = LANGUAGES.get(source.suffix, "")
    body = (
        f"# {source.name}\n\n"
        f"Copy the code block below, unchanged, into a file named `{source.name}`.\n\n"
        f"{fence}{language}\n{text.rstrip(chr(10))}\n{fence}\n"
    )
    target.with_name(source.name + ".md").write_text(body, encoding="utf-8")


def add_starter_note(skill_md: Path) -> None:
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"---\n.*?\n---\n+", text, re.DOTALL)
    head = match.group(0) if match else ""
    skill_md.write_text(head + STARTER_NOTE + text[len(head):], encoding="utf-8")


def build(output: Path) -> None:
    if output.exists():
        shutil.rmtree(output)
    (output / ".claude-plugin").mkdir(parents=True)

    manifest = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
    for field in DROPPED_MANIFEST_FIELDS:
        manifest.pop(field, None)
    manifest.update(DIRECTORY_LINKS)
    (output / ".claude-plugin/plugin.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    shutil.copy2(ROOT / ".claude-plugin/icon.png", output / ".claude-plugin/icon.png")
    shutil.copy2(ROOT / ".mcp.json", output / ".mcp.json")
    shutil.copy2(ROOT / "LICENSE", output / "LICENSE")
    (output / "README.md").write_text(README, encoding="utf-8")
    shutil.copytree(ROOT / "agents", output / "agents")

    for source in sorted((ROOT / "skills").rglob("*")):
        relative = source.relative_to(ROOT)
        if source.is_dir() or any(part.startswith(".") for part in relative.parts):
            continue
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.suffix.lower() in KEEP_AS_IS:
            shutil.copy2(source, target)
        else:
            wrap_starter(source, target)

    for assets in sorted((output / "skills").glob("*/assets")):
        if any(path.name.endswith(tuple(f"{s}.md" for s in LANGUAGES)) for path in assets.rglob("*")):
            add_starter_note(assets.parent / "SKILL.md")


def snapshot(folder: Path) -> dict:
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="Fail if claude-directory/ is out of date")
    args = parser.parse_args()

    if not args.check:
        build(OUTPUT)
        return 0

    with tempfile.TemporaryDirectory() as temp:
        fresh = Path(temp) / "claude-directory"
        build(fresh)
        if not OUTPUT.exists() or snapshot(fresh) != snapshot(OUTPUT):
            print("claude-directory/ is out of date. Run: python3 scripts/build-claude-directory.py", file=sys.stderr)
            return 1
    print("claude-directory/ is up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
