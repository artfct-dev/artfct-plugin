<p align="center">
  <a href="https://artfct.dev"><img src="assets/artfct-logo.svg" alt="Artfct" width="72" height="72"></a>
</p>

<h1 align="center">Artfct plugin</h1>

<p align="center">Connect your AI tool to <a href="https://artfct.dev">Artfct</a>, the shared library for what your team's AI tools make.</p>

Artfct keeps the reports, dashboards, specs, tables and mockups your team's AI tools make in one place. This plugin connects your AI tool to your team's Artfct workspace and teaches it when to publish something worth keeping, and when to search the library before it starts new work.

## What you get

- **Browse the library.** Ask **Open my Artfct library** to search your workspace in an interactive panel on hosts that support MCP Apps. In supported desktop chats, you can also open the library from the sidebar or conversation panel. Preview an artifact’s text, add its reference to the chat, or open the full artifact in Artfct.
- **Use Artfct in the composer.** On hosts with plugin item mentions, look up an Artfct artifact by title with `@`. On hosts with native plugin settings, change your save preference from the Artfct plugin details.
- **Set up.** Ask your AI to set up Artfct (in Claude, run `/artfct:onboard`; in Cursor, run `/onboard`). It checks the connection, then asks whether to offer to save reusable work or never offer. Tell your AI any time to change it.
- **Publish.** Ask to publish to Artfct or accept an offer for a specific item. The former “always” setting now means “ask first”, including when inherited from your team. Choosing “never” turns off offers. You can still request publication.
- **Search.** Before research, a report or an analysis, your AI searches what the team already has and says which artifacts it used.
- **Collaborate.** Your AI reads before it updates, so it never overwrites a teammate's newer version, and it can read and add comments.
- **Timely reminders.** Claude Code and manually installed Codex plugins can remind the agent at session start to look for prior team work and follow your Artfct save preference. Codex asks you to review and trust the hook before it runs.
- **Templates and formats.** Kanban boards, a team wiki, an announcement board, decision posts, memos, design handoffs and slide decks, plus guidance for one-pagers, fliers and email previews.

## Install

For repository installs, use `artfct-dev/artfct-plugin`. The OpenAI directory build is prepared separately through the submission portal.

| Client | How |
|---|---|
| Claude app and Cowork | **Customize > Plugins > Add > Add marketplace**, enter `artfct-dev/artfct-plugin`, then add the Artfct plugin. |
| Claude Code | `/plugin marketplace add artfct-dev/artfct-plugin`, then `/plugin install artfct@artfct` |
| Codex | `codex plugin marketplace add artfct-dev/artfct-plugin`, then `codex plugin add artfct@artfct` |
| OpenClaw | `openclaw plugins install artfct --marketplace https://github.com/artfct-dev/artfct-plugin` |
| Hermes Agent | `hermes plugins install artfct-dev/artfct-plugin`, then `hermes plugins enable artfct` |
| VS Code | Run **Chat: Install Plugin from Source** and enter `https://github.com/artfct-dev/artfct-plugin` |
| Devin CLI | `devin plugins install artfct-dev/artfct-plugin` |
| Cursor | Copy the plugin into `~/.cursor/plugins/local/artfct`, reload the window, then open **Customize** to confirm components. MCP tools only: [install deeplink](cursor://anysphere.cursor-deeplink/mcp/install?name=artfct&config=eyJ1cmwiOiJodHRwczovL2FydGZjdC5kZXYvbWNwIn0=) (tools without the rule or Librarian). Hosted Cloud Agents load only plugins installed for the account or team. |
| Antigravity | `agy plugin install https://github.com/artfct-dev/artfct-plugin` |
| Kiro | **Powers > Add Custom Power > Import power from a repository URL**, then enter `https://github.com/artfct-dev/artfct-plugin` |
| Grok Build | Reads the same marketplace as Claude Code. |
| MausBot (OpenMausBot desktop) | Add `https://artfct.dev/mcp` as a remote (streamable HTTP) MCP server, import the 14 skills from this repo's `skills/` folder, then approve the Artfct sign-in. |
| Other [Agent Plugins clients](https://agent-plugins.org/compatible-clients) | Add `https://github.com/artfct-dev/artfct-plugin` with your client's plugin install. |

Then:

1. Approve the Artfct sign-in page when it opens. You never paste a password or a token.
2. Ask your AI to **set up Artfct**. It confirms which workspace you are connected to, so you can check it is your team's, and asks how you want it to save what it makes.

After that, ask for work as usual. Ask it to publish a report to Artfct, or ask what the team already made on a topic.

### Research with the Artfct Librarian

Ask **Have the Artfct Librarian find the current decision and cite its sources.**
The Librarian searches your workspace, reads the promising artifacts and their
comments, and returns a brief with titles, IDs, versions, and any conflicting decisions.

| Host | Librarian setup |
| --- | --- |
| Claude Code | Bundled as `artfct:artfct-librarian`. |
| Cursor | Bundled as `artfct-librarian`. |
| Antigravity | Bundled as `artfct-librarian`. |
| Codex | Copy [the role](integrations/codex/artfct-librarian.toml) to `.codex/agents/` for a project or `~/.codex/agents/` for your account. Connect Artfct in the parent session, then ask Codex to delegate to `artfct-librarian`. |
| Other hosts | Ask the main agent to research the decision in Artfct and cite the artifact versions. |

The Librarian’s instructions limit it to research. Its tool permissions depend
on the host and the connected Artfct account.

## What it connects to

The plugin connects to one remote MCP server, `https://artfct.dev/mcp`, and includes fourteen skills. Claude Code, Cursor and Antigravity also load the bundled Librarian. Cursor and Antigravity load the library-grounding rule.

- **Core:** `onboard`, `artfct`, `artfct-publish`, `artfct-search`, `artfct-collaborate` and `artfct-data`
- **Templates:** `artfct-templates`, `artfct-kanban`, `artfct-team-wiki`, `artfct-announcements` and `artfct-handoffs`
- **Formats:** `artfct-context-post`, `artfct-team-doc`, `artfct-handoff` and `presentation`

The session-start hooks only print a fixed reminder. They make no network calls and read no files. The OpenAI directory package uses skills and MCP to guide agents.

## Data

When you publish, your AI sends the artifact's files and title to your team's Artfct workspace, and you choose who can see it. When you search, it sends your search words and reads back the matching artifacts you are allowed to see. When you tell your AI how you want it to save what it makes (ask first or never offer), that choice is stored in your Artfct account, and a team admin can set a default for the team. Nothing else leaves your computer. See the [privacy policy](https://artfct.dev/privacy).

## Support

Questions or problems: https://artfct.dev/support. To report a security issue, use the same page. Terms are at https://artfct.dev/terms.

## For contributors

This repository is the plugin. The repo root is the package, in two formats that share one `skills/` folder: [Agent Plugins 1.0.0](https://agent-plugins.org/specification) (`plugin.json`, `mcp.json`) and the Claude plugin format (`.claude-plugin/`, `.mcp.json`). It is also the source of truth for the skills, so edit them here. They came over from the Artfct app with their history, so `git log --follow` reaches back past the move. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the package rules and the checks to run before a release.

## License

MIT. See [`LICENSE`](LICENSE).
