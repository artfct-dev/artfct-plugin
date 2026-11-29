# Artfct plugin for Claude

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
