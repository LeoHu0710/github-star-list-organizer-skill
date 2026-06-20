#!/usr/bin/env python3
import argparse
import base64
import json
import re
import subprocess
import sys
import tempfile
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path


DEFAULT_LIST_DESCRIPTIONS = OrderedDict([
    ("AI - LLM From Scratch", "LLM implementation, training, fine-tuning, and model internals."),
    ("AI - Agents & Coding", "AI agents, coding assistants, agent skills, and agent-native workflows."),
    ("AI - Document AI & OCR", "PDF, OCR, document parsing, and extraction tools for AI workflows."),
    ("AI - Workflows & APIs", "LLM APIs, Dify workflows, prompt/research workflows, and AI app glue."),
    ("ML - Deep Learning Learning", "Deep learning courses, tutorials, paper implementations, and roadmaps."),
    ("ML - Vision & Generative Media", "Computer vision, face analysis, diffusion, and video generation."),
    ("Data - Engineering & Analytics", "Data engineering, SQL, BI, schema diagrams, and analytics context."),
    ("Data - Finance & Trading", "Finance terminals, quantitative finance, and trading agents."),
    ("Dev - Learning & Algorithms", "Algorithms, coding practice, programming tutorials, and build-from-scratch resources."),
    ("Dev - Free Resources & Awesome Lists", "Free APIs, books, services, domains, and curated awesome lists."),
    ("Dev - Tools & Platforms", "Developer infrastructure, package tools, containers, monitoring, and local utilities."),
    ("Apps - Productivity & Operations", "Productivity apps, support desks, project management, CRM, and operations platforms."),
    ("Personal - Life & Language", "Personal learning, language, cooking, and non-code life references."),
    ("Needs Review - Unclassified", "Low-confidence repositories that need human review before GitHub sync."),
    ("Misc - Utilities & Other", "Useful repositories that do not fit the other flat lists."),
])

README_KEYWORDS = [
    "agent", "agents", "ai", "api", "benchmark", "chatgpt", "coding", "database",
    "deep-learning", "diffusion", "document", "evaluation", "eval", "finance",
    "free", "llm", "machine-learning", "memory", "ocr", "pdf", "rag", "retrieval",
    "sql", "trading", "transformer", "vision",
]

SUGGESTION_PATTERNS = [
    (
        "AI - Evaluation & Benchmarking",
        {"evaluation", "eval", "benchmark", "benchmarks"},
        "LLM, agent, or AI system evaluation and benchmarking.",
    ),
    (
        "AI - Agent Memory",
        {"memory", "long-term-memory", "retrieval", "personalization"},
        "Agent memory, persistence, and personalization infrastructure.",
    ),
    (
        "AI - Multimodal Generation",
        {"multimodal", "video", "audio", "image", "generation"},
        "Multimodal AI generation across image, video, audio, or mixed media.",
    ),
]


def load_rules(path):
    descriptions = OrderedDict(DEFAULT_LIST_DESCRIPTIONS)
    overrides = {}
    rules_path = Path(path)
    if rules_path.exists():
        data = json.loads(rules_path.read_text(encoding="utf-8"))
        descriptions.update(data.get("list_descriptions", {}))
        overrides.update(data.get("overrides", {}))
    return descriptions, overrides


def run(command):
    result = subprocess.run(command, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        message = result.stderr.strip() or result.stdout.strip() or "command failed"
        raise RuntimeError(message)
    return result.stdout


def run_graphql(query, variables=None):
    payload = {"query": query, "variables": variables or {}}
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".json", delete=True) as handle:
        json.dump(payload, handle)
        handle.flush()
        return json.loads(run(["gh", "api", "graphql", "--input", handle.name]))


def flatten_paginated_response(payload):
    data = json.loads(payload)
    if all(isinstance(item, list) for item in data):
        return [repo for page in data for repo in page]
    return data


def fetch_starred_repos():
    payload = run(["gh", "api", "user/starred", "--paginate", "--slurp"])
    return flatten_paginated_response(payload)


def fetch_readme_text(repo_name, char_limit):
    try:
        payload = run(["gh", "api", f"repos/{repo_name}/readme"])
    except RuntimeError:
        return ""
    data = json.loads(payload)
    content = data.get("content") or ""
    if not content:
        return ""
    try:
        decoded = base64.b64decode(content, validate=False).decode("utf-8", errors="replace")
    except (ValueError, TypeError):
        return ""
    return decoded[:char_limit]


def get_existing_user_lists():
    query = """
    query {
      viewer {
        lists(first: 100) {
          nodes {
            id
            name
            description
            items(first: 100) {
              totalCount
              nodes {
                ... on Repository { id nameWithOwner }
              }
            }
          }
        }
      }
    }
    """
    data = run_graphql(query)
    return data["data"]["viewer"]["lists"]["nodes"]


def summarize_readme(repo_name, readme_text):
    compact = normalize_text(readme_text)
    sentences = split_sentences(compact)
    purpose = next((sentence for sentence in sentences if 20 <= len(sentence) <= 220), "")
    features = extract_feature_lines(readme_text)
    evidence_keywords = extract_keywords(compact)
    likely_use_cases = infer_use_cases(evidence_keywords, compact)
    confidence = min(1.0, 0.25 + (0.15 * min(len(evidence_keywords), 4)) + (0.15 if purpose else 0) + (0.1 if features else 0))
    if not compact:
        confidence = 0.0

    return {
        "repo": repo_name,
        "purpose": purpose,
        "features": features[:5],
        "likely_use_cases": likely_use_cases,
        "evidence_keywords": evidence_keywords,
        "confidence": round(confidence, 2),
    }


def normalize_text(value):
    value = re.sub(r"`{1,3}[^`]*`{1,3}", " ", value or "")
    value = re.sub(r"https?://\S+", " ", value)
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"[#>*_\[\]()]|!\[[^\]]*\]", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def split_sentences(text):
    return [item.strip(" -:") for item in re.split(r"(?<=[.!?。！？])\s+", text) if item.strip()]


def extract_feature_lines(readme_text):
    lines = []
    for line in (readme_text or "").splitlines():
        stripped = line.strip()
        if stripped.startswith(("- ", "* ", "• ")):
            value = normalize_text(stripped[2:])
            if 4 <= len(value) <= 160:
                lines.append(value)
    return lines


def extract_keywords(text):
    lower = text.lower()
    found = []
    for keyword in README_KEYWORDS:
        if keyword in lower and keyword not in found:
            found.append(keyword)
    return found[:12]


def infer_use_cases(keywords, text):
    use_cases = []
    keyword_set = set(keywords)
    if {"agent", "memory"} & keyword_set and "memory" in keyword_set:
        use_cases.append("agent memory")
    if {"ocr", "pdf", "document"} & keyword_set:
        use_cases.append("document extraction")
    if {"evaluation", "eval", "benchmark"} & keyword_set:
        use_cases.append("evaluation and benchmarking")
    if {"llm", "transformer", "chatgpt"} & keyword_set:
        use_cases.append("LLM development")
    if {"finance", "trading"} & keyword_set:
        use_cases.append("finance and trading")
    if not use_cases and text:
        use_cases.append("general reference")
    return use_cases[:4]


def classify_repo(repo, overrides):
    name = repo.get("name") or repo.get("full_name") or ""
    if name in overrides:
        return overrides[name]

    readme_summary = repo.get("readme_summary") or {}
    if readme_summary and readme_summary.get("confidence", 0) < 0.2 and not repo.get("description") and not repo.get("topics"):
        return "Needs Review - Unclassified"

    text = " ".join([
        name,
        repo.get("description", "") or "",
        " ".join(repo.get("topics", []) or []),
        readme_summary.get("purpose", ""),
        " ".join(readme_summary.get("features", [])),
        " ".join(readme_summary.get("likely_use_cases", [])),
        " ".join(readme_summary.get("evidence_keywords", [])),
    ]).lower()

    if any(term in text for term in ["ocr", "pdf", "document", "parser", "extract"]):
        return "AI - Document AI & OCR"
    if any(term in text for term in ["trading", "finance", "fintech", "quantitative"]):
        return "Data - Finance & Trading"
    if any(term in text for term in ["agent", "claude-code", "coding-agent", "assistant"]):
        return "AI - Agents & Coding"
    if any(term in text for term in ["llm", "gpt", "language-model", "from-scratch"]):
        return "AI - LLM From Scratch"
    if any(term in text for term in ["deep-learning", "machine-learning", "transformers", "pytorch"]):
        return "ML - Deep Learning Learning"
    if any(term in text for term in ["face", "vision", "diffusion", "video"]):
        return "ML - Vision & Generative Media"
    if any(term in text for term in ["sql", "database", "dataengineering", "analytics", "bi"]):
        return "Data - Engineering & Analytics"
    if any(term in text for term in ["awesome", "free", "api", "books", "resources"]):
        return "Dev - Free Resources & Awesome Lists"
    if any(term in text for term in ["algorithm", "leetcode", "tutorial", "programming"]):
        return "Dev - Learning & Algorithms"
    if any(term in text for term in ["container", "package", "monitoring", "tool"]):
        return "Dev - Tools & Platforms"
    if any(term in text for term in ["crm", "support", "project-management", "dashboard"]):
        return "Apps - Productivity & Operations"
    if any(term in text for term in ["english", "cook", "life"]):
        return "Personal - Life & Language"
    if readme_summary:
        return "Needs Review - Unclassified"
    return "Misc - Utilities & Other"


def normalize_repo(repo, overrides, readme_summary=None):
    updated_at = repo.get("updated_at") or repo.get("updated") or ""
    normalized = {
        "node_id": repo.get("node_id") or repo.get("id") or "",
        "name": repo.get("full_name") or repo.get("name") or "",
        "url": repo.get("html_url") or repo.get("url") or "",
        "description": repo.get("description") or "",
        "language": repo.get("language") or "Unknown",
        "stars": int(repo.get("stargazers_count", repo.get("stars", 0)) or 0),
        "forks": int(repo.get("forks_count", repo.get("forks", 0)) or 0),
        "updated": updated_at[:10] if updated_at else "",
        "topics": list(repo.get("topics") or []),
        "archived": bool(repo.get("archived")),
        "is_fork": bool(repo.get("fork", repo.get("is_fork", False))),
    }
    if readme_summary:
        normalized["readme_summary"] = readme_summary
    normalized["list"] = classify_repo(normalized, overrides)
    return normalized


def sort_repos(repos):
    return sorted(repos, key=lambda repo: (repo.get("list", ""), -repo.get("stars", 0), repo.get("name", "").lower()))


def group_by_list(repos, descriptions):
    grouped = OrderedDict()
    for list_name in descriptions:
        matches = [repo for repo in repos if repo.get("list") == list_name]
        if matches:
            grouped[list_name] = sorted(matches, key=lambda repo: (-repo["stars"], repo["name"].lower()))
    unknown = [repo for repo in repos if repo.get("list") not in descriptions]
    if unknown:
        grouped["Misc - Utilities & Other"] = sorted(unknown, key=lambda repo: (-repo["stars"], repo["name"].lower()))
    return grouped


def build_list_plan(repos, descriptions):
    return OrderedDict((name, [repo["name"] for repo in items]) for name, items in group_by_list(repos, descriptions).items())


def build_taxonomy_suggestions(repos, min_repos=2):
    suggestions = []
    for list_name, keywords, rationale in SUGGESTION_PATTERNS:
        matches = []
        matched_keywords = set()
        for repo in repos:
            if repo.get("list") != "Needs Review - Unclassified":
                continue
            summary = repo.get("readme_summary") or {}
            repo_keywords = set(summary.get("evidence_keywords", []))
            if repo_keywords & keywords:
                matches.append(repo["name"])
                matched_keywords.update(repo_keywords & keywords)
        if len(matches) >= min_repos:
            suggestions.append({
                "suggested_list": list_name,
                "rationale": rationale,
                "repos": sorted(matches),
                "evidence_keywords": sorted(matched_keywords),
                "status": "requires_user_approval",
            })
    return suggestions


def render_markdown(repos, descriptions, account):
    grouped = group_by_list(repos, descriptions)
    lines = [
        f"# {account} GitHub Stars",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"Total repositories: {len(repos)}",
        "",
        "## Summary",
        "",
        "| GitHub List | Repositories |",
        "| --- | ---: |",
    ]
    for list_name, items in grouped.items():
        lines.append(f"| {escape_cell(list_name)} | {len(items)} |")
    for list_name, items in grouped.items():
        lines.extend(["", f"## {list_name}", "", descriptions.get(list_name, ""), "", "| Repository | Language | Stars | Updated | Description |", "| --- | --- | ---: | --- | --- |"])
        for repo in items:
            lines.append(
                f"| [{escape_link(repo['name'])}]({repo['url']}) | {escape_cell(repo['language'])} | "
                f"{repo['stars']} | {repo['updated']} | {escape_cell(repo['description'])} |"
            )
    lines.append("")
    return "\n".join(lines)


def escape_cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def escape_link(value):
    return str(value).replace("[", "\\[").replace("]", "\\]")


def build_readme_summaries(raw_repos, char_limit, skip_readmes):
    summaries = OrderedDict()
    for repo in raw_repos:
        repo_name = repo.get("full_name") or repo.get("name") or ""
        if repo.get("readme_summary"):
            summaries[repo_name] = repo["readme_summary"]
            continue
        readme_text = "" if skip_readmes else fetch_readme_text(repo_name, char_limit)
        summaries[repo_name] = summarize_readme(repo_name, readme_text)
    return summaries


def write_plan_outputs(raw_repos, rules_path, account, readme_char_limit=10000, skip_readmes=False):
    descriptions, overrides = load_rules(rules_path)
    readme_summaries = build_readme_summaries(raw_repos, readme_char_limit, skip_readmes)
    repos = sort_repos([
        normalize_repo(repo, overrides, readme_summaries.get(repo.get("full_name") or repo.get("name") or ""))
        for repo in raw_repos
    ])
    Path("starred_repos.json").write_text(json.dumps(repos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    Path("repo_readme_summaries.json").write_text(json.dumps(readme_summaries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    Path("github_star_lists.json").write_text(json.dumps(build_list_plan(repos, descriptions), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    Path("taxonomy_suggestions.json").write_text(json.dumps(build_taxonomy_suggestions(repos), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    Path("README.md").write_text(render_markdown(repos, descriptions, account), encoding="utf-8")
    return repos, descriptions


def create_user_list(name, description):
    mutation = """
    mutation($name: String!, $description: String!) {
      createUserList(input: {name: $name, description: $description, isPrivate: false}) {
        list { id name }
      }
    }
    """
    return run_graphql(mutation, {"name": name, "description": description})["data"]["createUserList"]["list"]


def update_user_lists_for_item(item_id, list_ids):
    mutation = """
    mutation($itemId: ID!, $listIds: [ID!]!) {
      updateUserListsForItem(input: {itemId: $itemId, listIds: $listIds}) {
        item { ... on Repository { nameWithOwner } }
      }
    }
    """
    run_graphql(mutation, {"itemId": item_id, "listIds": list_ids})


def sync_lists(repos, descriptions):
    existing = get_existing_user_lists()
    lists_by_name = {item["name"]: item for item in existing}
    for list_name in build_list_plan(repos, descriptions):
        if list_name not in lists_by_name:
            created = create_user_list(list_name, descriptions.get(list_name, ""))
            lists_by_name[created["name"]] = {"id": created["id"], "name": created["name"], "items": {"nodes": []}}

    current_by_repo = {}
    for user_list in lists_by_name.values():
        for item in user_list.get("items", {}).get("nodes", []):
            if item and item.get("id"):
                current_by_repo.setdefault(item["id"], set()).add(user_list["id"])

    for repo in repos:
        if not repo.get("node_id"):
            continue
        target_id = lists_by_name[repo["list"]]["id"]
        list_ids = set(current_by_repo.get(repo["node_id"], set()))
        list_ids.add(target_id)
        update_user_lists_for_item(repo["node_id"], sorted(list_ids))


def stale_lists(target_names):
    return [item for item in get_existing_user_lists() if item["name"] not in target_names]


def delete_user_list(list_id):
    mutation = """
    mutation($id: ID!) {
      deleteUserList(input: {listId: $id}) { clientMutationId }
    }
    """
    run_graphql(mutation, {"id": list_id})


def command_snapshot(args):
    snapshot = {"starred_repos": fetch_starred_repos(), "existing_lists": get_existing_user_lists()}
    Path(args.output).write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


def command_plan(args):
    raw_repos = json.loads(Path(args.input).read_text(encoding="utf-8")) if args.input else fetch_starred_repos()
    repos, _ = write_plan_outputs(raw_repos, args.rules, args.account, args.readme_char_limit, args.skip_readmes)
    print(
        "Wrote README.md, starred_repos.json, repo_readme_summaries.json, "
        f"github_star_lists.json, and taxonomy_suggestions.json for {len(repos)} repositories."
    )


def command_sync(args):
    raw_repos = fetch_starred_repos()
    repos, descriptions = write_plan_outputs(raw_repos, args.rules, args.account, args.readme_char_limit, args.skip_readmes)
    sync_lists(repos, descriptions)
    print(f"Synced {len(repos)} repositories into GitHub Star Lists.")


def command_verify(args):
    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    actual = {item["name"]: item["items"]["totalCount"] for item in get_existing_user_lists()}
    mismatches = []
    for name, repos in plan.items():
        if actual.get(name) != len(repos):
            mismatches.append((name, len(repos), actual.get(name)))
    if mismatches:
        for name, expected, got in mismatches:
            print(f"mismatch: {name}: expected {expected}, got {got}")
        return 1
    print(f"Verified {len(plan)} GitHub Star Lists.")
    return 0


def command_list_stale(args):
    target_names = set(json.loads(Path(args.plan).read_text(encoding="utf-8")))
    stale = stale_lists(target_names)
    for item in stale:
        print(f"{item['name']}\t{item['items']['totalCount']}\t{item['id']}")
    if not stale:
        print("No stale lists found.")


def command_delete_stale(args):
    if not args.yes:
        raise RuntimeError("delete-stale requires --yes after explicit user confirmation")
    target_names = set(json.loads(Path(args.plan).read_text(encoding="utf-8")))
    stale = stale_lists(target_names)
    for item in stale:
        delete_user_list(item["id"])
        print(f"Deleted {item['name']}")


def build_parser():
    parser = argparse.ArgumentParser(description="Organize GitHub starred repositories into prefixed flat Star Lists.")
    parser.add_argument("--rules", default="star_list_rules.json", help="Optional classification rules JSON.")
    parser.add_argument("--account", default="GitHub", help="Account label for README.md.")
    parser.add_argument("--readme-char-limit", type=int, default=10000, help="Characters of README evidence to inspect per repo.")
    parser.add_argument("--skip-readmes", action="store_true", help="Skip README fetching and use only repo metadata.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    snapshot = subparsers.add_parser("snapshot", help="Fetch starred repos and current GitHub Star Lists.")
    snapshot.add_argument("--output", default="github_star_snapshot.json")
    snapshot.set_defaults(func=command_snapshot)

    plan = subparsers.add_parser("plan", help="Write README.md, starred_repos.json, and github_star_lists.json.")
    plan.add_argument("--input", help="Use an existing JSON repo snapshot instead of calling GitHub.")
    plan.set_defaults(func=command_plan)

    sync = subparsers.add_parser("sync", help="Create lists and assign repositories on GitHub.")
    sync.set_defaults(func=command_sync)

    verify = subparsers.add_parser("verify", help="Compare GitHub list counts with github_star_lists.json.")
    verify.add_argument("--plan", default="github_star_lists.json")
    verify.set_defaults(func=command_verify)

    stale = subparsers.add_parser("list-stale", help="List GitHub Star Lists not in github_star_lists.json.")
    stale.add_argument("--plan", default="github_star_lists.json")
    stale.set_defaults(func=command_list_stale)

    delete = subparsers.add_parser("delete-stale", help="Delete stale GitHub Star Lists after confirmation.")
    delete.add_argument("--plan", default="github_star_lists.json")
    delete.add_argument("--yes", action="store_true", help="Required after explicit user confirmation.")
    delete.set_defaults(func=command_delete_stale)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = args.func(args)
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return int(result or 0)


if __name__ == "__main__":
    raise SystemExit(main())
