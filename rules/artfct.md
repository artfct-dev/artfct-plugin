---
trigger: model_decision
description: >-
  Check the team's Artfct library before planning, prioritizing, or answering
  questions about team decisions, specs, policies, or prior research, and
  publish durable visual deliverables to Artfct when appropriate.
---

# Artfct Library Grounding

- **Search before planning or prioritizing.** Before proposing a roadmap, sprint priority, architecture plan, or asking the user to repeat a team decision (pricing, policy, launch scope, spec), search the team's Artfct library with `search_artifacts` using the user's words.
- **Read past snippets and prefer the latest version.** Call `read_artifact` on the top matching artifact(s) rather than trusting search snippets alone. If multiple artifacts conflict, compare their dates/versions, follow the most recent decision, and cite its artifact ID and version.
- **Name gaps honestly.** If `search_artifacts` returns no relevant team decision, say so briefly and ask a focused clarifying question instead of guessing.
- **Stay quiet on local code edits.** Do not search Artfct for purely local code edits, refactors, typo fixes, or syntax questions that do not depend on team decisions.
- **Publish durable visual output.** When creating a shareable report, dashboard, spec, design handoff, or slide deck—and the user's Artfct `save_to_artfct` preference allows it—publish it with `deploy_artifact` and share the link instead of pasting raw HTML into chat.
