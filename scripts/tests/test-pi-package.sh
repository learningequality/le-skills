#!/usr/bin/env bash
# Tests for the Pi package: package.json's pi manifest and pi/helpers-on-path.js
# Usage: ./test-pi-package.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

TESTS_PASSED=0
TESTS_FAILED=0

pass() {
  echo -e "${GREEN}PASS${NC}: $1"
  TESTS_PASSED=$((TESTS_PASSED + 1))
}

fail() {
  echo -e "${RED}FAIL${NC}: $1"
  TESTS_FAILED=$((TESTS_FAILED + 1))
}

check() {
  local desc="$1"
  shift
  if "$@"; then pass "$desc"; else fail "$desc"; fi
}

# --- Manifest ---

manifest_paths() {
  jq -r '.pi.skills[], .pi.extensions[]' "$REPO_ROOT/package.json"
}
missing=""
while read -r path; do
  [ -e "$REPO_ROOT/$path" ] || missing="$missing $path"
done < <(manifest_paths)
check "every manifest path exists${missing:+ (missing:$missing)}" test -z "$missing"
check "every pi/*.js is a manifest extension" \
  test "$(cd "$REPO_ROOT" && ls pi/*.js | sed 's|^|./|' | sort)" = "$(jq -r '.pi.extensions[]' "$REPO_ROOT/package.json" | sort)"
check "gallery keyword set" jq -e '.keywords | index("pi-package")' "$REPO_ROOT/package.json" > /dev/null

# --- helpers-on-path.js ---

NODE="$(command -v node || true)"
if [ -z "$NODE" ]; then
  echo "SKIP: node not installed; helpers-on-path tests not run"
else
  WORK=$(cd "$(mktemp -d)" && pwd -P)
  trap 'rm -rf "$WORK"' EXIT
  # Node loads .js as CommonJS unless a package.json says module; Pi does not care.
  mkdir -p "$WORK/pkg/pi" "$WORK/pkg/scripts" "$WORK/extensions"
  cp "$REPO_ROOT/pi/helpers-on-path.js" "$WORK/pkg/pi/"
  echo '{"type":"module"}' > "$WORK/pkg/package.json"
  ln -s "$WORK/pkg/pi/helpers-on-path.js" "$WORK/extensions/helpers.js"

  # Loads the extension, runs its factory twice (a /reload), prints PATH.
  load_twice() {
    "$NODE" --input-type=module -e "
      const { default: ext } = await import(process.argv[1]);
      ext({}); ext({});
      console.log(process.env.PATH);
    " "$1"
  }

  out=$(PATH="/usr/bin:/bin" load_twice "$WORK/pkg/pi/helpers-on-path.js")
  check "scripts/ prepended to PATH" test "$out" = "$WORK/pkg/scripts:/usr/bin:/bin"
  out=$(PATH="/usr/bin:/bin" load_twice "$WORK/extensions/helpers.js")
  check "symlinked extension finds the package's scripts/" test "$out" = "$WORK/pkg/scripts:/usr/bin:/bin"
  out=$(PATH="/usr/bin:$WORK/pkg/scripts:/bin" load_twice "$WORK/pkg/pi/helpers-on-path.js")
  check "PATH already holding scripts/ left alone" test "$out" = "/usr/bin:$WORK/pkg/scripts:/bin"
fi

echo ""
echo "========================================="
echo -e "Tests passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Tests failed: ${RED}$TESTS_FAILED${NC}"

if [[ $TESTS_FAILED -gt 0 ]]; then
  exit 1
fi
echo -e "${GREEN}All tests passed!${NC}"
