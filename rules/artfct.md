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
- **Ask before publishing.** Publish only on request or approval for this item. Follow `artfct-publish` for reusable work. The `save_to_artfct` preference controls whether to offer. A legacy `always` means `ask` and `never` means skip the offer.
