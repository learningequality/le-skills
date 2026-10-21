#!/usr/bin/env bash
# Install or update le-skills for Codex CLI. Pi installs it as a package.
# Usage: bash scripts/install-agents.sh [--no-fetch]
#
# Checks out the newest v* release tag of this clone, links every skill into
# ~/.agents/skills and writes a wrapper per helper into ~/.local/bin.
# --no-fetch skips the update and links the current checkout.

set -euo pipefail

CLONE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
SKILLS_DEST="$HOME/.agents/skills"
BIN_DEST="$HOME/.local/bin"
MARKER="# le-skills wrapper"

case "${1:-}" in
  ""|--no-fetch) ;;
  *) echo "Usage: bash scripts/install-agents.sh [--no-fetch]" >&2; exit 2 ;;
esac

if [ "${1:-}" != "--no-fetch" ]; then
  if [ -n "$(git -C "$CLONE" status --porcelain --untracked-files=no)" ]; then
    echo "le-skills: $CLONE has local changes; commit or discard them, then re-run." >&2
    exit 1
  fi
  git -C "$CLONE" fetch --quiet --tags
  latest="$(git -C "$CLONE" for-each-ref --count=1 --sort=-v:refname --format='%(refname:short)' 'refs/tags/v*')"
  if [ -n "$latest" ]; then
    if git -C "$CLONE" cat-file -e "$latest:scripts/install-agents.sh" 2> /dev/null; then
      git -C "$CLONE" checkout --quiet --detach "$latest"
      # Run the checked-out release's installer, not this one.
      exec bash "$CLONE/scripts/install-agents.sh" --no-fetch
    fi
    echo "le-skills: $latest has no scripts/install-agents.sh; installing the current checkout." >&2
  fi
fi

mkdir -p "$SKILLS_DEST" "$BIN_DEST"

# Drop our wrappers and links, then recreate them: prunes anything a release
# removed, and links left dangling by a moved clone. A wrapper's marker line
# names the clone that wrote it.
roots=("$CLONE")
for entry in "$BIN_DEST"/*; do
  [ -f "$entry" ] || continue
  line2=""
  { read -r _ && read -r line2; } < "$entry" 2>/dev/null || true
  [[ "$line2" == "$MARKER: "* ]] || continue
  roots+=("${line2#"$MARKER: "}")
  rm "$entry"
done
for entry in "$SKILLS_DEST"/*; do
  [ -L "$entry" ] || continue
  target="$(readlink "$entry")"
  for root in "${roots[@]}"; do
    if [[ "$target" == "$root/skills/"* ]]; then
      rm "$entry"
      break
    fi
  done
done

for dir in "$CLONE"/skills/*/; do
  dir="${dir%/}"
  name="${dir##*/}"
  if [ -e "$SKILLS_DEST/$name" ] || [ -L "$SKILLS_DEST/$name" ]; then
    echo "le-skills: skipping skill $name: $SKILLS_DEST/$name already exists" >&2
    continue
  fi
  ln -s "$dir" "$SKILLS_DEST/$name"
done

# Wrappers, not symlinks: helpers locate lib/ via BASH_SOURCE, which a symlink
# would resolve to ~/.local/bin.
for helper in "$CLONE"/scripts/*; do
  name="${helper##*/}"
  [ -f "$helper" ] && [ -x "$helper" ] && [[ "$name" != *.sh ]] || continue
  if [ -e "$BIN_DEST/$name" ] || [ -L "$BIN_DEST/$name" ]; then
    echo "le-skills: skipping helper $name: $BIN_DEST/$name already exists" >&2
    continue
  fi
  printf '#!/usr/bin/env bash\n%s: %s\nexec %q "$@"\n' "$MARKER" "$CLONE" "$helper" > "$BIN_DEST/$name"
  chmod +x "$BIN_DEST/$name"
done

# Earlier releases linked the Pi gate here; the Pi package loads it now.
PI_EXT="${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}/extensions/le-skills-terse-writing-gate.js"
if [ -L "$PI_EXT" ]; then
  target="$(readlink "$PI_EXT")"
  for root in "${roots[@]}"; do
    if [[ "$target" == "$root/pi/"* ]]; then
      rm "$PI_EXT"
      echo "le-skills: removed $PI_EXT; for Pi, run: pi install git:git@github.com:learningequality/le-skills" >&2
      break
    fi
  done
fi

# Codex trusts a hook by its definition hash, so this command must not change between releases.
CODEX_HOOKS="${CODEX_HOME:-$HOME/.codex}/hooks.json"
GATE_CMD="bash $(printf %q "$CLONE/scripts/terse-writing-gate.sh")"
register_codex_gate() {
  if ! command -v jq > /dev/null; then
    echo "le-skills: install jq, then re-run to register the terse-writing gate with Codex." >&2
    return
  fi
  mkdir -p "${CODEX_HOOKS%/*}"
  [ -s "$CODEX_HOOKS" ] || echo '{}' > "$CODEX_HOOKS"
  if ! jq empty "$CODEX_HOOKS" 2>/dev/null; then
    echo "le-skills: $CODEX_HOOKS is not valid JSON; terse-writing gate not registered with Codex." >&2
    return
  fi
  local new
  if ! new=$(jq --arg c "$GATE_CMD" '
      def ours: (.command? // "") | endswith("/scripts/terse-writing-gate.sh");
      if any(.hooks.PreToolUse[]?.hooks[]?; ours)
      then (.hooks.PreToolUse[].hooks[]? | select(ours)) |= (.command = $c | .timeout = 30)
      else .hooks.PreToolUse += [{matcher: "Bash", hooks: [{type: "command", command: $c, timeout: 30}]}]
      end
    ' "$CODEX_HOOKS" 2>/dev/null); then
    echo "le-skills: $CODEX_HOOKS has an unexpected shape; terse-writing gate not registered with Codex." >&2
    return
  fi
  [ "$new" = "$(jq . "$CODEX_HOOKS")" ] && return
  # Write through, not mv: keeps a symlinked hooks.json a symlink.
  printf '%s\n' "$new" > "$CODEX_HOOKS"
  echo "le-skills: registered the terse-writing gate in $CODEX_HOOKS; trust it once in Codex (/hooks)."
  echo "le-skills: if Codex /hooks lists nothing, set codex_hooks = true under [features] in ${CODEX_HOOKS%/*}/config.toml."
}
register_codex_gate

case ":$PATH:" in
  *":$BIN_DEST:"*) ;;
  *) echo "le-skills: add $BIN_DEST to your PATH so agents can run the helper scripts." >&2 ;;
esac

echo "le-skills: installed $(git -C "$CLONE" describe --tags --always) from $CLONE"
