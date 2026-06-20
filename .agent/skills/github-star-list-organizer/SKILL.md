---
name: github-star-list-organizer
description: Organize GitHub starred repositories into prefixed flat GitHub Star Lists using gh, README evidence, and controlled taxonomy expansion. Use when Codex needs to snapshot starred repos, inspect repo READMEs before classification, create local list plans, suggest new categories without auto-syncing them, sync approved Star Lists to GitHub, verify counts, and optionally remove old Star Lists only after explicit user confirmation.
---

# GitHub Star List Organizer

## Core Workflow

Use the bundled script for deterministic work:

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py --help
```

Follow this order:

1. Verify `gh auth status` succeeds. If GitHub rejects Star List mutations, refresh the token with `gh auth refresh -h github.com -s user`.
2. Snapshot current state before mutations:
   ```bash
   python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py snapshot
   ```
3. Generate the local plan and report. By default this inspects the first 10,000 characters of each repository README:
   ```bash
   python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py plan
   ```
4. Review `repo_readme_summaries.json`, `github_star_lists.json`, and `taxonomy_suggestions.json` with the user if categories are subjective.
5. Sync approved prefixed flat lists to GitHub:
   ```bash
   python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py sync
   ```
6. Verify GitHub list counts match the local plan:
   ```bash
   python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py verify
   ```
7. Detect stale lists:
   ```bash
   python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py list-stale
   ```
8. Ask the user whether to delete stale lists. If and only if the user explicitly confirms, run:
   ```bash
   python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py delete-stale --yes
   ```

## Safety Rules

- Never delete GitHub Star Lists automatically.
- Never run `delete-stale --yes` unless the user has explicitly agreed after seeing the stale list names and item counts.
- Never unstar repositories as part of this workflow.
- Sync must preserve existing list memberships by adding target list IDs instead of replacing all list IDs.
- Never create a new taxonomy category directly from README inspection. Write proposed new categories to `taxonomy_suggestions.json` first and ask the user to approve them.
- Do not sync `Needs Review - Unclassified` as a permanent final category without user review; treat it as a holding area for low-confidence classification.
- Treat list deletion as destructive even though deleting a list does not unstar repositories.
- If a command fails because the token lacks the `user` scope, request/perform `gh auth refresh -h github.com -s user` before retrying.

## Classification

The default plan uses flat names with hierarchy simulated through prefixes:

- `AI - ...`
- `ML - ...`
- `Data - ...`
- `Dev - ...`
- `Apps - ...`
- `Personal - ...`
- `Misc - ...`
- `Needs Review - ...` for low-confidence items awaiting user decisions

If the user's repo set needs custom categories, create `star_list_rules.json` in the working directory with this shape:

```json
{
  "list_descriptions": {
    "AI - Agents & Coding": "AI agents, coding assistants, and agent workflows."
  },
  "overrides": {
    "owner/repo": "AI - Agents & Coding"
  }
}
```

Then rerun `plan`, review `github_star_lists.json`, and only then run `sync`.

## README Evidence

Use README evidence before final classification. The script fetches a medium-depth README sample by default and writes compact evidence to `repo_readme_summaries.json`:

- purpose
- features
- likely use cases
- evidence keywords
- confidence

Use this evidence together with repo description and topics. If README fetching fails, continue with description/topics and mark low-confidence items for review.

For faster dry-runs or offline tests, use:

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py --skip-readmes plan
```

For deeper inspection, adjust:

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py --readme-char-limit 12000 plan
```

## Controlled Expansion

Keep taxonomy stable by default. If README evidence reveals a new theme that does not fit existing lists:

1. Put affected repos in `Needs Review - Unclassified`.
2. Write candidate categories to `taxonomy_suggestions.json`.
3. Suggest new categories only when at least 2-3 repos support the theme.
4. Ask the user to approve any new category.
5. After approval, add it to `star_list_rules.json` under `list_descriptions` and add repo-specific `overrides`.
6. Rerun `plan`, review outputs, then run `sync`.

## Outputs

The script writes these local records in the current working directory:

- `github_star_snapshot.json`: Raw starred repositories and existing GitHub lists.
- `repo_readme_summaries.json`: Compact README evidence used for classification.
- `starred_repos.json`: Normalized repositories with assigned `list`.
- `github_star_lists.json`: List name to repository names.
- `taxonomy_suggestions.json`: Proposed new categories that require user approval.
- `README.md`: Human-readable report grouped by Star List.
