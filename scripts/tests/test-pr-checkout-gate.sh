#!/usr/bin/env bash
set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

pass() { echo -e "${GREEN}PASS${NC}: $1"; }
fail() { echo -e "${RED}FAIL${NC}: $1"; exit 1; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_DIR="$SCRIPT_DIR/../../skills"
CHECKOUT_LINE='(^[[:space:]]*|\|\| )gh pr checkout'
mapfile -t SKILL_FILES < <(grep -rlE "$CHECKOUT_LINE" "$SKILLS_DIR")
[[ ${#SKILL_FILES[@]} -gt 0 ]] || fail "no skill runs gh pr checkout"

WORK_DIR=$(mktemp -d)
trap 'rm -rf "$WORK_DIR"' EXIT

mkdir "$WORK_DIR/bin" "$WORK_DIR/repo"
cat > "$WORK_DIR/bin/gh" << 'MOCK_SCRIPT'
#!/usr/bin/env bash
echo "$*"
MOCK_SCRIPT
chmod +x "$WORK_DIR/bin/gh"

git -C "$WORK_DIR/repo" init -q
git -C "$WORK_DIR/repo" -c user.name=t -c user.email=t@t commit -q --allow-empty -m one
HEAD_SHA=$(git -C "$WORK_DIR/repo" rev-parse HEAD)
OTHER_SHA=0000000000000000000000000000000000000000

checks_out() {
    local file="$1" head_sha="$2" line
    line=$(grep -m1 -E "$CHECKOUT_LINE" "$file")
    line="${line//<head-sha>/$head_sha}"
    line="${line//<pr-number>/42}"
    (cd "$WORK_DIR/repo" && PATH="$WORK_DIR/bin:$PATH" bash -c "$line") | grep -qx 'pr checkout 42'
}

test_checkout_gate() {
    local file="$1"
    if checks_out "$file" "$HEAD_SHA"; then
        fail "$file runs gh pr checkout when HEAD is the PR head"
    fi
    pass "$file skips gh pr checkout when HEAD is the PR head"
    if ! checks_out "$file" "$OTHER_SHA"; then
        fail "$file skips gh pr checkout when HEAD is not the PR head"
    fi
    pass "$file runs gh pr checkout when HEAD is not the PR head"
}

test_pr_view_fetches_head_oid() {
    local file="$1"
    if grep -F 'gh pr view <pr-number> --json' "$file" | grep -q 'headRefOid'; then
        pass "$file fetches headRefOid"
    else
        fail "$file must fetch headRefOid in its gh pr view --json call"
    fi
}

test_no_unguarded_checkout() {
    local bare
    bare=$(grep -rnE '^[[:space:]]*gh pr checkout' "$SKILLS_DIR" || true)
    if [[ -n "$bare" ]]; then
        fail "gh pr checkout without a HEAD guard: $bare"
    else
        pass "Every gh pr checkout in skills is guarded"
    fi
}

test_push_names_pr_branch() {
    local file="$1" pushes bare
    pushes=$(grep -E '^[[:space:]]*git push' "$file" || true)
    [[ -z "$pushes" ]] && return
    bare=$(grep -vF '<push-remote> HEAD:<headRefName>' <<< "$pushes" || true)
    if [[ -n "$bare" ]]; then
        fail "$file pushes without naming the PR branch: $bare"
    fi
    if ! grep -F 'gh pr view <pr-number> --json' "$file" | grep -q 'headRepository'; then
        fail "$file must fetch headRepository to pick <push-remote>"
    fi
    if ! grep -F 'https://github.com/<headRepository.nameWithOwner>.git' "$file" \
        | grep -F 'git@github.com:<headRepository.nameWithOwner>.git' | grep -qF 'gh config get git_protocol'; then
        fail "$file must fall back to the head repository URL in gh's git_protocol for <push-remote>"
    fi
    pass "$file pushes HEAD to the PR branch on <push-remote>"
}

test_gh_ci_uses_sha() {
    local file="$1" by_branch
    by_branch=$(grep -nE '^[[:space:]]*gh-ci [a-z]+ <(branch|headRefName)>' "$file" || true)
    if [[ -n "$by_branch" ]]; then
        fail "$file passes gh-ci a branch name that a skipped checkout never creates: $by_branch"
    fi
    pass "$file passes gh-ci a SHA"
}

absorbs_into_target() {
    local line="$1" detach="$2" repo
    repo=$(mktemp -d "$WORK_DIR/absorb.XXXXXX")
    (
        cd "$repo"
        export GIT_SEQUENCE_EDITOR=true
        unset GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL
        git init -q -b feat
        git config user.name t
        git config user.email t@t
        printf 'a\nb\nc\n' > f
        git add f
        git commit -q -m base
        git update-ref refs/remotes/upstream/main HEAD
        printf 'a\nB\nc\n' > f
        git commit -q -am target
        [[ "$detach" == detached ]] && git checkout -q --detach
        printf 'a\nX\nc\n' > f
        git add f
        bash -c "$line" > "$repo.log" 2>&1 || { cat "$repo.log" >&2; exit 1; }
        git diff --cached --quiet || exit 1
        [[ $(git rev-list --count upstream/main..HEAD) == 1 ]] || exit 1
        [[ $(git show HEAD:f) == $'a\nX\nc' ]]
    )
}

test_absorb_runs() {
    local file="$1" line state
    line=$(grep -m1 -E '^[[:space:]]*git absorb' "$file" || true)
    [[ -z "$line" ]] && return
    if ! command -v git-absorb > /dev/null; then
        pass "$file git absorb (skipped: no git-absorb)"
        return
    fi
    line="${line//<remote>\/<baseRefName>/upstream/main}"
    for state in branch detached; do
        if ! absorbs_into_target "$line" "$state"; then
            fail "$file git absorb line does not fold the staged hunk into its commit on a $state HEAD: $line"
        fi
        pass "$file git absorb folds the staged hunk into its commit on a $state HEAD"
    done
}

for file in "${SKILL_FILES[@]}"; do
    test_checkout_gate "$file"
    test_pr_view_fetches_head_oid "$file"
    test_push_names_pr_branch "$file"
    test_gh_ci_uses_sha "$file"
    test_absorb_runs "$file"
done
test_no_unguarded_checkout

echo ""
echo -e "${GREEN}All tests passed!${NC}"
