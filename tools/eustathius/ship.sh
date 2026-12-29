# ship.sh "说明" [卷...]
msg="$1"; shift
T='

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CbntvqL3jzZ7SuhKLavCGZ'
git add texts glossary release-notes tools
git commit -qm "$msg$T"
git fetch -q origin main
if ! git merge --no-edit -q origin/main >/dev/null 2>&1; then echo "合并冲突"; sh tools/merge_main.sh; git add glossary/names.tsv releases.txt; git commit -q --no-edit || exit 1; fi
if [ $# -gt 0 ]; then for v in "$@"; do grep -qx "$v" releases.txt || echo "$v" >> releases.txt; done; git add releases.txt; git commit -qm "$* 排入发布队列$T"; fi
git push -q origin claude/project-thread-nl7hhp
