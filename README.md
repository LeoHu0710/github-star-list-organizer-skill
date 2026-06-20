# GitHub Star List Organizer Skill

This repository publishes a Codex-compatible agent skill for organizing GitHub starred repositories into GitHub Star Lists.

The skill snapshots your starred repositories, inspects repository README evidence, builds a local classification plan, and then syncs only the approved list assignments back to GitHub. It is designed to keep taxonomy changes reviewable and to avoid destructive list cleanup unless the user explicitly confirms it.

Chinese documentation: [README.zh-TW.md](README.zh-TW.md)

## What It Does

- Fetches your GitHub starred repositories with `gh`.
- Reads repository README content as classification evidence.
- Groups repositories into prefixed flat GitHub Star Lists such as `AI - Agents & Coding` and `Dev - Tools & Platforms`.
- Writes local review files before any GitHub mutation.
- Creates or updates public GitHub Star Lists after approval.
- Verifies GitHub list counts against the local plan.
- Lists stale GitHub Star Lists and deletes them only after explicit confirmation.

## Prerequisites

- Python 3.9 or newer.
- GitHub CLI (`gh`) installed.
- A valid GitHub CLI login:

```bash
gh auth status
```

If GitHub rejects Star List mutations, refresh the token with the `user` scope:

```bash
gh auth refresh -h github.com -s user
```

## Skill Layout

```text
.agent/
  skills/
    github-star-list-organizer/
      SKILL.md
      agents/
        openai.yaml
      scripts/
        github_star_list_organizer.py
```

## Install

Copy or keep the `.agent/skills/github-star-list-organizer` directory in a workspace where your agent runtime can discover local skills.

For Codex-style workspaces, the skill can be referenced as:

```text
$github-star-list-organizer
```

## Basic Workflow

Run commands from the repository root.

1. Check the bundled command:

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py --help
```

2. Snapshot your current stars and lists:

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py snapshot
```

3. Generate a local plan:

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py plan
```

4. Review the generated files:

```text
github_star_snapshot.json
repo_readme_summaries.json
starred_repos.json
github_star_lists.json
taxonomy_suggestions.json
README.md
```

5. Sync approved lists to GitHub:

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py sync
```

6. Verify GitHub list counts:

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py verify
```

7. Inspect stale lists:

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py list-stale
```

8. Delete stale lists only after you explicitly approve the list names and counts:

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py delete-stale --yes
```

## Custom Classification Rules

Create `star_list_rules.json` in the working directory to add list descriptions or force repo-specific assignments:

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

Rerun `plan`, review the output, and sync only after the result looks right.

## Safety Notes

- The skill never unstars repositories.
- It does not delete GitHub Star Lists unless `delete-stale --yes` is run after explicit confirmation.
- Sync preserves existing list memberships by adding the target list instead of replacing all lists.
- New taxonomy categories are written to `taxonomy_suggestions.json` for review before use.
- `Needs Review - Unclassified` is a temporary holding list and should be reviewed before final sync.

## Sensitive Data Review

This repository should not contain GitHub tokens, API keys, private SSH keys, local machine paths, or generated personal star snapshots.

Before publishing changes, scan the skill files:

```bash
rg -n --hidden -i "(api[_-]?key|secret|token|password|credential|private[_-]?key|github_pat_|ghp_|sk-)" .agent README.md README.zh-TW.md
```

Generated files such as `github_star_snapshot.json`, `starred_repos.json`, and `repo_readme_summaries.json` may contain your personal starred repository history. Review them carefully before committing or publishing.
