# Contributing to the Artfct plugin

This repo is the Artfct plugin. The repo root is the package, and it loads in four formats:

- **Agent Plugins 1.0.0** for Codex, VS Code, GitHub Copilot, OpenClaw, Hermes and the other [compatible clients](https://agent-plugins.org/compatible-clients).
- **The Cursor plugin format** for Cursor (and Grok Build when it loads `.cursor-plugin/`), through `.cursor-plugin/plugin.json` with Cursor-specific rules, agents, hooks and MCP config under `integrations/cursor/`.
- **The Claude plugin format** for Claude Code, the Claude app, Cowork and Grok Build, through the marketplace in `.claude-plugin/marketplace.json`.
- **The Antigravity plugin format** for the Antigravity App, Antigravity CLI (`agy`), and IDE extensions, through `.antigravity-plugin/plugin.json` and `mcp_config.json`.

This repo owns the skills. Edit them here, not in the Artfct app.

## Layout

```text
plugin.json                         Agent Plugins manifest
mcp.json                            Agent Plugins MCP config (streamable-http)
.cursor-plugin/plugin.json          Cursor plugin manifest (closed schema; no author.url)
integrations/cursor/mcp.json        Cursor MCP config (url only; no streamable-http type)
integrations/cursor/hooks.json      Cursor sessionStart hook (additional_context)
integrations/cursor/rules/          Cursor .mdc grounding rule (alwaysApply: false)
integrations/cursor/agents/         Cursor Librarian (shared body + readonly: true)
.antigravity-plugin/plugin.json     Antigravity Marketplace manifest
mcp_config.json                     Antigravity MCP config (remote HTTPS + OAuth)
.claude-plugin/plugin.json          Claude manifest
.claude-plugin/marketplace.json     Claude marketplace (source "./", this repo)
.claude-plugin/icon.png             Claude icon
.mcp.json                           Claude MCP config (type: http)
skills/<name>/SKILL.md              shared across all formats
agents/artfct-librarian.md          portable read-only subagent (Antigravity + Claude Code)
hooks/hooks.json                    Claude SessionStart hook
hooks/codex.json                    Codex SessionStart hook
rules/artfct.md                     Antigravity model-decision rule for search/publish grounding
assets/artfct-logo.png              512×512 padded logo (Cursor + Codex)
assets/artfct-logo.svg              1:1 padded logo (Marketplace icon + README)
README.md                           user-facing: install, what it does, what data it sends
CONTRIBUTING.md                     these rules
LICENSE
scripts/vendor/cursor-plugin.schema.json  vendored Cursor manifest schema (pinned commit)
scripts/build-claude-directory.py   builds claude-directory/ from the sources above
claude-directory/                   Claude plugin directory build (generated; do not edit)
```

The package sits at the repo root on purpose. Clients that install straight from a git URL, such as Hermes, look for `plugin.json` at the root of the repository. Codex, OpenClaw and Claude find the plugin through `.claude-plugin/marketplace.json`, whose `source` is `./`. Do not move the package into a subfolder.

Everything in the repo ships to users, because the repo is the package. Do not add `AGENTS.md`, `CLAUDE.md` or other files that agent clients load as instructions: a client that installs the plugin could read them as instructions for its user's project. Contributor notes go in this file.

Keep `.claude-plugin/` and `.mcp.json` where they are. Claude finds them only at those paths. Moving them into a reverse-domain folder breaks the Claude install.

## Claude plugin directory build

The Claude plugin directory accepts only Markdown, text, JSON, YAML and images from unverified organizations, with no command hooks and only the manifest fields Claude Code reads. The repo root can't meet that and still serve the other marketplaces, so the directory gets its own folder, `claude-directory/`, which is what we submit. It holds the same skills and Librarian agent, the Claude manifest without `network`, and `.mcp.json`. Starter files that aren't Markdown, JSON or PNG are stored as `<file>.md` code blocks. It has no hooks, rules or scripts.

Never edit `claude-directory/` by hand. After any change to the skills, agents, `.claude-plugin/plugin.json` or `.mcp.json`, run `python3 scripts/build-claude-directory.py` and commit the result. `python3 scripts/build-claude-directory.py --check` fails when the folder is out of date.

## Rules for every change

- **Keep all four manifests in step.** `version`, `description`, `homepage`, `repository`, `license` and `keywords` match in `plugin.json`, `.claude-plugin/plugin.json`, `.antigravity-plugin/plugin.json`, and `.cursor-plugin/plugin.json`. The Cursor manifest also needs `displayName`, `publisher`, `logo`, and explicit `rules` / `agents` / `hooks` paths. Its `author` block may only have `name` (and optional `email`) — never `url`. The server URL matches in `mcp.json`, `.mcp.json`, `mcp_config.json`, and `integrations/cursor/mcp.json`.
- **Keep `plugin.json` closed.** Only fields from the [1.0.0 manifest schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json). Claude-only fields such as `displayName` go only in `.claude-plugin/plugin.json`. Cursor-only fields stay in `.cursor-plugin/plugin.json`. Client-specific behavior for Agent Plugins goes under `extensions` with a reverse-domain key.
- **Keep Cursor paths explicit.** Point `.cursor-plugin/plugin.json` `rules`, `agents` and `hooks` at `integrations/cursor/` so Cursor does not load Claude-format `hooks/hooks.json` or Antigravity-format `rules/artfct.md`. Keep `.cursor-plugin/` and `integrations/cursor/` out of `claude-directory/` and the OpenAI ZIP. The Cursor Librarian keeps the shared agent body and adds `readonly: true`; `scripts/check-repo.py` asserts the bodies match.
- **Cursor hooks and rules.** Use camelCase events (`sessionStart`) and `additional_context` output. The session-start hook uses `printf` (same shell built-in as Claude) plus a Codex-style `commandWindows` `Write-Output` for hosts that run hooks through PowerShell. Cursor's public docs only document `command`; `commandWindows` is best-effort and unverified on Cursor itself. Do not depend on Node or Python being on PATH. The grounding rule is Apply Intelligently (`alwaysApply: false`) with a description, matching Antigravity's `model_decision` intent; the rule text still says to stay quiet on pure local edits. `sessionStart` does not run in hosted cloud agents.
- **Match spec versions.** The `$schema` in `plugin.json` and `mcp.json` name the same Agent Plugins version.
- **Stay inside the package.** Every file the plugin uses lives in this repo. No symlinks out of it, and no `../` paths.
- **Skills are flat.** Each skill is `skills/<name>/SKILL.md`, exactly one level down. Its frontmatter has a `name` equal to the directory name and a non-empty `description` ([Agent Skills spec](https://agentskills.io/specification)). Starters and references sit next to it in `assets/` and `references/`.
- **No local runtime.** The plugin needs no Node, Python, or installed runtime. The Claude, Codex and Cursor session-start hooks print fixed notes using shell built-ins (`printf` / PowerShell `Write-Output`). They make no network calls and read no files. The only MCP server is the hosted `https://artfct.dev/mcp`.
- **Host-specific hooks and agents.** Claude Code discovers `hooks/hooks.json`. The portable OpenAI extension explicitly points Codex at `hooks/codex.json`. Codex runs it after the user trusts it. Cursor loads `integrations/cursor/hooks.json` through the Cursor manifest. The OpenAI directory ZIP omits hook files and the manifest reference. `agents/artfct-librarian.md` is shared with Antigravity and uses the common frontmatter; Cursor uses a copy under `integrations/cursor/agents/` with `readonly: true`. Its read-only instructions are behavioral.
- **MausBot loads it differently.** OpenMausBot desktop does not read `.claude-plugin/marketplace.json`; it registers the remote MCP server from `mcp.json` and imports the `skills/` folder. Keep the `mcp.json` URL and the `skills/<name>/SKILL.md` shape stable so that path keeps working, and read the installed version back from `version` in `plugin.json`.
- **Skills defer to the server.** The `artfct-{publish,search,collaborate,data}` skills mirror the server's `get_guidance` topics word for word. The `onboard` skill only drives the server's onboarding steps, so the `host` values it names must be ones the server accepts. Change the server guidance first, then the skill here.

## What clients check

A conforming client enforces the list below on this package. It is the [client conformance checklist](https://agent-plugins.org/client-implementers/conformance) for Agent Plugins 1.0.0, which is non-normative. The [specification](https://agent-plugins.org/specification) governs when wording differs. Read it as the set of ways our package can fail to load.

### Plugin loader

- Load a plugin from a directory and enforce the filesystem-resolved package boundary.
- Select locally supported manifest rules from `$schema`; do not retrieve a schema during loading.
- Validate the closed `plugin.json` schema and required `$schema` and `name` fields.
- Report and ignore unknown top-level fields.
- Ignore a non-object `extensions` field and unimplemented extension namespaces.
- Reject other fatal manifest violations before component discovery.

### Discovery and isolation

- Discover supported component types only from their fixed locations.
- Treat missing component locations as valid absence.
- Isolate invalid component types, skills, and MCP entries at their specified boundaries.
- Ignore unsupported component types and support at least one of skills or MCP servers.

### MCP support

- If MCP is implemented, support at least one of stdio and Streamable HTTP; support for both is recommended.
- Use each server entry's declared transport for the initial connection attempt.
- Validate the closed top-level document and each server entry independently.
- Resolve stdio commands as single executable tokens.
- Provide `PLUGIN_ROOT` and a dedicated persistent `PLUGIN_DATA` directory.
- Expand only the two defined placeholders and only in `args`, `env` values, and `cwd`.
- Enforce working-directory containment and remote URL/header requirements.
- Continue loading after an independent MCP server fails.

### Versioning

- Require matching Agent Plugins versions in `plugin.json` and `mcp.json`.
- Never reassign a published canonical schema identifier to different contents.
- Allow plugins to continue targeting older versions according to locally supported compatibility policy.

### What this means for us

| Client behavior | Consequence for this package |
|---|---|
| Closed manifest, fatal violations rejected | A bad `plugin.json` blocks the whole plugin, skills and MCP together. Validate it before every release. |
| Unknown top-level fields reported | Extra fields load but print warnings. Keep Claude-only fields out of `plugin.json`. |
| Fixed locations only | Skills outside `skills/<name>/` and MCP config outside `mcp.json` are invisible. |
| Invalid skills and MCP entries isolated | A broken `SKILL.md` drops only that skill, so check every skill's frontmatter rather than relying on a load test. |
| Clients may support stdio only | Our server is `streamable-http`. A stdio-only client loads the skills without the tools. Older OpenClaw builds did this. |
| No schema fetch at load time | The `$schema` URL must be the exact canonical 1.0.0 identifier, not a mirror or a `latest` alias. |
| Matching versions required | Bump `plugin.json` and `mcp.json` `$schema` together when targeting a new spec version. |
| Package boundary enforced | A symlink or path that resolves outside the repo fails the load. |

## Validate before a release

```sh
# Claude format
claude plugin validate .

# Antigravity format (strict on everything except expected multi-tool files)
agy plugin validate --json . | jq -e '
  .manifest as $manifest |
  [.findings[] | select(
    .severity == "error" or (
      .severity == "warning" and
      (.file != ".mcp.json" and .file != "mcp.json" and .file != "AGENTS.md" and .file != "hooks/hooks.json" and .file != "hooks/codex.json") and
      (.file != "plugin.json" or $manifest == "plugin.json")
    )
  )] | length == 0
'

# Agent Plugins format: both documents against the canonical 1.0.0 schemas
npx -y ajv-cli@5 validate --spec=draft2020 --strict=false \
  -s <(curl -s https://agent-plugins.org/schemas/1.0.0/plugin.schema.json) -d plugin.json
npx -y ajv-cli@5 validate --spec=draft2020 --strict=false \
  -s <(curl -s https://agent-plugins.org/schemas/1.0.0/mcp.schema.json) -d mcp.json

# Cursor format: covered by scripts/check-repo.py against the vendored schema
python3 -m pip install pyyaml jsonschema
python3 scripts/version.py --check
python3 scripts/check-repo.py

# Skills: name matches the directory, description is present
for f in skills/*/SKILL.md; do
  d=$(basename "$(dirname "$f")")
  grep -q "^name: $d$" "$f" && grep -q '^description: .' "$f" || echo "bad frontmatter: $f"
done
```

Then install from this checkout in at least one Agent Plugins client (Codex CLI in a temporary profile is the quickest). Confirm it lists every skill and registers the `artfct` MCP server.

## Releasing

1. Bump `version` in all four manifests (`scripts/version.py` covers them).
2. Update the skill list in `README.md` if skills were added or removed.
3. Merge to `main` and tag `vX.Y.Z`. The Claude marketplace reads `main`. Update any other listings that pin a version.

## OpenAI directory

Build a dedicated upload from the shared release tree with
`python3 scripts/package-openai.py /tmp/artfct-openai.zip`. The output path
must not already exist. The archive includes the shared skills and OpenAI
listing metadata. The OpenAI upload uses `https://artfct.dev/mcp/chatgpt` and
the **With MCP** submission flow. Repository installs use the existing
`/mcp` configuration.

After the RUB-643 server is deployed, connect and scan it in the submission
portal, then test on a fresh install. Check Settings **Connect**, in-chat
**Sign me in to Artfct**, a draft-spec request that finds a prior decision, and
a visual publish request under the user's save preference. In a host with MCP Apps,
try **Open my Artfct library**, open the sidebar and conversation entries, search
for a known artifact, and open a result. Ask to show that artifact in the chat
and check that its card displays the title, version, link, and text preview.
Use **Use in chat** and confirm the composer contains the artifact reference.
In hosts that support the extensions, search for an artifact with a composer
mention and change the personal save preference from plugin settings. Confirm
the choice also appears in `get_connection`.
Check the text and link fallback on a host without MCP Apps.

See the [OpenAI submission guide](https://developers.openai.com/plugins/deploy/submission).

## Releases

Merging to `main` does not change the version by itself. To ship:

1. Run **Prepare release** from the Actions tab and pick `patch`, `minor`, `major` or an exact version. It opens a `Release vX.Y.Z` PR that bumps `plugin.json`, `.claude-plugin/plugin.json`, `.antigravity-plugin/plugin.json`, `.cursor-plugin/plugin.json` and the `claude-directory/` build.
2. Merge that PR. The **Release** workflow tags `vX.Y.Z` and publishes the GitHub Release with notes generated from the merged PRs.

`scripts/version.py` does the bump locally too. The **Check** workflow fails a PR when manifests disagree or `claude-directory/` is stale.

## Required checks

The **Check** workflow runs on every PR and on main:

- Manifest versions agree
- `claude-directory/` is in sync with `scripts/build-claude-directory.py`
- Manifests, skill and agent front matter, directory rules (no hooks, scripts or unknown manifest fields) and relative Markdown links, through `scripts/check-repo.py`
- `claude plugin validate` for the repo root and `claude-directory/`, plus the marketplace manifest
- Secret scan with gitleaks
