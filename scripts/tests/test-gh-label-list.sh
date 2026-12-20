#!/usr/bin/env bash
# Tests for gh-label-list
# Usage: ./test-gh-label-list.sh
#
# Calls the actual script with a mock gh that, like the real one, returns 30 labels unless --limit asks for more.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_UNDER_TEST="$SCRIPT_DIR/../gh-label-list"

MOCK_DIR=$(mktemp -d)
trap 'rm -rf "$MOCK_DIR"' EXIT

cat > "$MOCK_DIR/gh" << 'MOCK_SCRIPT'
#!/usr/bin/env bash
limit=30
while [[ $# -gt 0 ]]; do
  [[ "$1" == "--limit" || "$1" == "-L" ]] && limit=$2
  shift
done
for i in $(seq 1 40); do
  ((i <= limit)) && printf 'label-%02d\n' "$i"
done
exit 0
MOCK_SCRIPT
chmod +x "$MOCK_DIR/gh"

count=$(PATH="$MOCK_DIR:$PATH" "$SCRIPT_UNDER_TEST" | wc -l)
if [[ "$count" -eq 40 ]]; then
  echo "PASS: lists every label past gh's default limit of 30"
else
  echo "FAIL: listed $count of 40 labels"
  exit 1
fi
