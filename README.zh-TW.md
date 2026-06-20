# GitHub Star List Organizer Skill

這個 repo 發布一個可供 Codex 類 agent 使用的 skill，用來把 GitHub starred repositories 整理成 GitHub Star Lists。

這個 skill 會先快照目前 starred repositories，讀取各 repo 的 README 作為分類依據，產生本地分類計畫，等你確認後再同步到 GitHub。它的設計重點是讓分類規則可審查、同步前可確認，並且不會在沒有明確同意時刪除既有 Star Lists。

英文文件：[README.md](README.md)

## 功能

- 使用 `gh` 取得你的 GitHub starred repositories。
- 讀取 repo README 內容作為分類證據。
- 將 repo 分到帶前綴的扁平 GitHub Star Lists，例如 `AI - Agents & Coding`、`Dev - Tools & Platforms`。
- 在修改 GitHub 之前，先輸出本地審查檔案。
- 在確認後建立或更新公開 GitHub Star Lists。
- 用本地計畫核對 GitHub 上的 list 數量。
- 列出已不在目前計畫內的 stale lists，且只有在明確確認後才會刪除。

## 前置需求

- Python 3.9 或更新版本。
- 已安裝 GitHub CLI (`gh`)。
- GitHub CLI 已登入且 token 有效：

```bash
gh auth status
```

如果 GitHub 拒絕 Star List 相關修改，請用 `user` scope 更新 token：

```bash
gh auth refresh -h github.com -s user
```

## Skill 結構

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

## 安裝方式

把 `.agent/skills/github-star-list-organizer` 保留或複製到 agent runtime 可以讀取本地 skills 的 workspace。

在 Codex 類 workspace 中，可以用以下名稱呼叫：

```text
$github-star-list-organizer
```

## 基本流程

以下指令都從 repo 根目錄執行。

1. 確認 bundled command 可用：

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py --help
```

2. 快照目前 stars 和 lists：

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py snapshot
```

3. 產生本地分類計畫：

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py plan
```

4. 審查產生的檔案：

```text
github_star_snapshot.json
repo_readme_summaries.json
starred_repos.json
github_star_lists.json
taxonomy_suggestions.json
README.md
```

5. 將確認後的 lists 同步到 GitHub：

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py sync
```

6. 核對 GitHub list 數量：

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py verify
```

7. 檢查 stale lists：

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py list-stale
```

8. 只有在你看過 list 名稱與數量並明確同意後，才刪除 stale lists：

```bash
python3 .agent/skills/github-star-list-organizer/scripts/github_star_list_organizer.py delete-stale --yes
```

## 自訂分類規則

如果你想新增分類說明或指定某個 repo 的分類，可以在工作目錄建立 `star_list_rules.json`：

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

接著重新執行 `plan`，確認輸出正確後再同步。

## 安全注意事項

- 這個 skill 不會 unstar repositories。
- 除非你在明確確認後執行 `delete-stale --yes`，否則不會刪除 GitHub Star Lists。
- 同步時會保留 repo 既有 list membership，只會加入目標 list，不會覆蓋所有 lists。
- 新分類會先寫到 `taxonomy_suggestions.json` 讓你審查，不會自動套用。
- `Needs Review - Unclassified` 是暫存分類，正式同步前應該先人工確認。

## 脫敏檢查

這個 repo 不應包含 GitHub token、API keys、私有 SSH keys、本機私有路徑，或個人 starred repo 快照。

發布前可以掃描 skill 檔案：

```bash
rg -n --hidden -i "(api[_-]?key|secret|token|password|credential|private[_-]?key|github_pat_|ghp_|sk-)" .agent README.md README.zh-TW.md
```

`github_star_snapshot.json`、`starred_repos.json`、`repo_readme_summaries.json` 這類生成檔可能包含你的個人 starred repo 歷史。提交或公開前請另外確認。
