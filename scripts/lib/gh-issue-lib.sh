#!/usr/bin/env bash
# Shared library for GitHub issue operations
# Source this file in other scripts: source "$(dirname "$0")/lib/gh-issue-lib.sh"
#
# Issue reference formats supported:
#   123 or #123           - current repo
#   repo#123              - same org, different repo
#   owner/repo#123        - fully qualified

# Get the current repo's owner (org) from git remote
# Usage: get_current_owner
# Output: prints the owner (e.g., "learningequality")
get_current_owner() {
  gh repo view --json owner --jq '.owner.login' 2>/dev/null
}

# Parse issue reference into full repo (owner/repo) and number components
# Usage: parse_issue_ref "kolibri#123"
# Output: prints "owner/repo number" (space-separated) or "- number" if current repo
# Returns: 0 on success, 1 on invalid format
parse_issue_ref() {
  local ref="$1"
  local number repo owner

  # Strip leading # if present
  ref="${ref#\#}"

  if [[ "$ref" =~ ^([^#]+)#([0-9]+)$ ]]; then
    # repo#123 or owner/repo#123 format
    repo="${BASH_REMATCH[1]}"
    number="${BASH_REMATCH[2]}"

    # If repo doesn't contain /, infer owner from current repo
    if [[ "$repo" != *"/"* ]]; then
      owner=$(get_current_owner)
      if [[ -n "$owner" ]]; then
        repo="${owner}/${repo}"
      fi
    fi

    echo "$repo" "$number"
  elif [[ "$ref" =~ ^[0-9]+$ ]]; then
    # Just a number - use "-" as placeholder for empty repo
    echo "-" "$ref"
  else
    echo "Error: Invalid issue reference format: $1" >&2
    echo "Supported formats: 123, #123, repo#123, owner/repo#123" >&2
    return 1
  fi
}

# Exit 3 with a "Skipped:" line when the viewer has no triage access to the repo
# Usage: require_triage "owner/repo" "set the issue type"   ("-" for the current repo)
require_triage() {
  local repo="$1" action="$2" permission
  if [[ "$repo" != "-" ]]; then
    permission=$(gh repo view "$repo" --json viewerPermission --jq '.viewerPermission' 2>/dev/null || true)
  else
    permission=$(gh repo view --json viewerPermission --jq '.viewerPermission' 2>/dev/null || true)
    repo="the current repo"
  fi
  if [[ "$permission" == "READ" || "$permission" == "NONE" ]]; then
    echo "Skipped: $action needs triage access to $repo, which this account does not have" >&2
    exit 3
  fi
}

# Get GitHub node ID for an issue
# Usage: get_issue_id "kolibri#123"
# Output: prints the node ID (e.g., "I_kwDOABC123")
# Returns: 0 on success, 1 if issue not found
get_issue_id() {
  local ref="$1"
  local parsed repo number id

  parsed=$(parse_issue_ref "$ref") || return 1
  read -r repo number <<< "$parsed"

  if [[ "$repo" != "-" ]]; then
    id=$(gh issue view "$number" -R "$repo" --json id --jq '.id' 2>/dev/null)
  else
    id=$(gh issue view "$number" --json id --jq '.id' 2>/dev/null)
  fi

  if [[ -z "$id" ]]; then
    echo "Error: Could not find issue $ref" >&2
    return 1
  fi

  echo "$id"
}

# Get issue details as JSON
# Usage: get_issue_json "kolibri#123" "title,body,state"
# Output: prints JSON with requested fields
# Returns: 0 on success, 1 if issue not found
get_issue_json() {
  local ref="$1"
  local fields="${2:-title,body,state}"
  local parsed repo number json

  parsed=$(parse_issue_ref "$ref") || return 1
  read -r repo number <<< "$parsed"

  if [[ "$repo" != "-" ]]; then
    json=$(gh issue view "$number" -R "$repo" --json "$fields" 2>/dev/null)
  else
    json=$(gh issue view "$number" --json "$fields" 2>/dev/null)
  fi

  if [[ -z "$json" ]]; then
    echo "Error: Could not find issue $ref" >&2
    return 1
  fi

  echo "$json"
}

# Format issue reference for display (normalizes to repo#number format)
# Usage: format_issue_ref "123" -> "#123" (current repo)
#        format_issue_ref "kolibri#123" -> "kolibri#123"
format_issue_ref() {
  local ref="$1"
  local parsed repo number

  parsed=$(parse_issue_ref "$ref") || return 1
  read -r repo number <<< "$parsed"

  if [[ "$repo" != "-" ]]; then
    echo "${repo}#${number}"
  else
    echo "#${number}"
  fi
}
