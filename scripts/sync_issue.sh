#!/bin/sh
# 把 issues/ 下的 markdown 发布或更新到 GitHub Issue（需要 gh 已登录或 GITHUB_TOKEN）
# 用法：
#   scripts/sync_issue.sh update 4 issues/0004-ai-agent.md
#   scripts/sync_issue.sh create "标题" issues/0005-xxx.md
set -e
REPO="${REPO:-songqian0888/homelab}"
case "$1" in
  update)
    [ -n "$2" ] && [ -f "$3" ] || { echo "usage: $0 update <issue-number> <file>"; exit 1; }
    gh issue edit "$2" --repo "$REPO" --body-file "$3"
    ;;
  create)
    [ -n "$2" ] && [ -f "$3" ] || { echo "usage: $0 create <title> <file>"; exit 1; }
    gh issue create --repo "$REPO" --title "$2" --body-file "$3"
    ;;
  *)
    echo "usage: $0 update <issue-number> <file> | create <title> <file>"; exit 1
    ;;
esac
