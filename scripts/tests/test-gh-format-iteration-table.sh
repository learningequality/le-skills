#!/usr/bin/env bash
# Tests for gh-format-iteration-table script
# Usage: ./test-gh-format-iteration-table.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT_UNDER_TEST="$SCRIPT_DIR/../gh-format-iteration-table"
TEMP_FILE=$(mktemp)
OUTPUT_FILE="/tmp/iteration-schedule.md"

# Cleanup on exit
trap 'rm -f "$TEMP_FILE"' EXIT

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

pass() {
  echo -e "${GREEN}PASS${NC}: $1"
}

fail() {
  echo -e "${RED}FAIL${NC}: $1"
  exit 1
}

# Helper to run script and get output file content
run_and_get_output() {
  "$SCRIPT_UNDER_TEST" "$TEMP_FILE" > /dev/null
  cat "$OUTPUT_FILE"
}

# Test fixture - schedule JSON with repo#number keys
FIXTURE_SCHEDULE='{
  "columns": ["Tue 1/21", "Wed 1/22", "Thu 1/23", "Fri 1/24", "Mon 1/27"],
  "rows": [
    {
      "issue": "kolibri#100",
      "title": "Issue A - Backend setup",
      "start_day": 0,
      "end_day": 0,
      "overflow": false,
      "track": "🔵"
    },
    {
      "issue": "kolibri#101",
      "title": "Issue B - Frontend work",
      "start_day": 1,
      "end_day": 2,
      "overflow": false,
      "track": "🔵"
    },
    {
      "issue": "kolibri#102",
      "title": "Issue C - Parallel task",
      "start_day": 0,
      "end_day": 2,
      "overflow": false,
      "track": "🟢"
    }
  ],
  "warnings": {
    "missing_complexity": [],
    "overflow": []
  }
}'

# Fixture with overflow
FIXTURE_OVERFLOW='{
  "columns": ["Tue 1/21", "Wed 1/22"],
  "rows": [
    {
      "issue": "kolibri#100",
      "title": "Overflowing issue",
      "start_day": 0,
      "end_day": 2,
      "overflow": true,
      "track": "🔵"
    }
  ],
  "warnings": {
    "missing_complexity": [],
    "overflow": ["kolibri#100"]
  }
}'

# Test 1: Script exists and is executable
test_script_exists() {
  if [[ -x "$SCRIPT_UNDER_TEST" ]]; then
    pass "Script exists and is executable"
  else
    fail "Script does not exist or is not executable at $SCRIPT_UNDER_TEST"
  fi
}

# Test 2: Shows usage when no arguments
test_usage_no_args() {
  local output
  if output=$("$SCRIPT_UNDER_TEST" 2>&1); then
    fail "Should exit non-zero when no arguments provided"
  else
    if echo "$output" | grep -qi "usage"; then
      pass "Shows usage when no arguments"
    else
      fail "Should show usage message"
    fi
  fi
}

# Test 3: Writes to output file and prints path
test_writes_to_file() {
  echo "$FIXTURE_SCHEDULE" > "$TEMP_FILE"
  local printed_path
  printed_path=$("$SCRIPT_UNDER_TEST" "$TEMP_FILE")

  if [[ "$printed_path" == "$OUTPUT_FILE" ]]; then
    pass "Prints output file path"
  else
    fail "Should print output file path, got: $printed_path"
  fi

  if [[ -f "$OUTPUT_FILE" ]]; then
    pass "Creates output file"
  else
    fail "Should create output file at $OUTPUT_FILE"
  fi
}

# Test 4: Outputs valid Markdown table
test_markdown_table_format() {
  echo "$FIXTURE_SCHEDULE" > "$TEMP_FILE"
  local output
  output=$(run_and_get_output)

  # Check for table header row with pipe separators
  if ! echo "$output" | grep -q "| Issue |"; then
    fail "Missing Issue column header"
  fi
  if ! echo "$output" | grep -q "| Track |"; then
    fail "Missing Track column header"
  fi

  # Check for separator row (|---|---|...)
  if ! echo "$output" | grep -qE '^\|[-: ]+\|'; then
    fail "Missing Markdown table separator row"
  fi

  pass "Outputs valid Markdown table format"
}

# Test 5: Includes date columns
test_date_columns_in_header() {
  echo "$FIXTURE_SCHEDULE" > "$TEMP_FILE"
  local output
  output=$(run_and_get_output)

  if ! echo "$output" | grep -q "Tue 1/21"; then
    fail "Missing date column Tue 1/21"
  fi
  if ! echo "$output" | grep -q "Mon 1/27"; then
    fail "Missing date column Mon 1/27"
  fi

  pass "Includes date columns in header"
}

# Test 6: Shows filled blocks for scheduled days
test_filled_blocks() {
  echo "$FIXTURE_SCHEDULE" > "$TEMP_FILE"
  local output
  output=$(run_and_get_output)

  # Issue kolibri#100 should have a block on day 0 (Tue 1/21)
  if ! echo "$output" | grep -E "kolibri#100|Issue A" | grep -q "█\|▓\|■\|━\|="; then
    fail "Issue kolibri#100 row should contain filled block for scheduled day"
  fi

  pass "Shows filled blocks for scheduled days"
}

# Test 7: Shows track emoji
test_track_emoji() {
  echo "$FIXTURE_SCHEDULE" > "$TEMP_FILE"
  local output
  output=$(run_and_get_output)

  if ! echo "$output" | grep -q "🔵"; then
    fail "Missing track emoji 🔵"
  fi
  if ! echo "$output" | grep -q "🟢"; then
    fail "Missing track emoji 🟢"
  fi

  pass "Shows track emojis"
}

# Test 8: Marks overflow with warning
test_overflow_indicator() {
  echo "$FIXTURE_OVERFLOW" > "$TEMP_FILE"
  local output
  output=$(run_and_get_output)

  # Should have overflow warning indicator (⚠️ or similar)
  if ! echo "$output" | grep -qE "⚠|overflow|\*\*"; then
    fail "Should indicate overflow with warning marker"
  fi

  pass "Marks overflow with warning indicator"
}

# Test 9: Truncates long titles
test_title_truncation() {
  local fixture_long_title='{
    "columns": ["Tue 1/21"],
    "rows": [{
      "issue": "kolibri#100",
      "title": "This is a very long issue title that should be truncated to fit in the table nicely without breaking layout",
      "start_day": 0,
      "end_day": 0,
      "overflow": false,
      "track": "🔵"
    }],
    "warnings": {"missing_complexity": [], "overflow": []}
  }'

  echo "$fixture_long_title" > "$TEMP_FILE"
  local output
  output=$(run_and_get_output)

  # Title in output should be shorter than original
  if echo "$output" | grep -q "without breaking layout"; then
    fail "Title should be truncated"
  fi

  # But should contain issue reference
  if ! echo "$output" | grep -q "kolibri#100"; then
    fail "Should still contain issue reference"
  fi

  pass "Truncates long titles"
}

# Test 10: Creates clickable links
test_issue_links() {
  echo "$FIXTURE_SCHEDULE" > "$TEMP_FILE"
  local output
  output=$(run_and_get_output)

  # Should have markdown links with GitHub URLs
  if ! echo "$output" | grep -q "](https://github.com/"; then
    fail "Should create GitHub links"
  fi

  # Should link to correct issue URL
  if ! echo "$output" | grep -q "kolibri/issues/100"; then
    fail "Should link to correct issue URL"
  fi

  pass "Creates clickable links"
}

# Test 11: Reads .schedule from plan JSON
test_reads_plan_json() {
  # Wrap schedule in full plan output format
  local plan_json='{
    "issues": {},
    "schedule": '"$FIXTURE_SCHEDULE"'
  }'
  echo "$plan_json" > "$TEMP_FILE"
  local output
  output=$(run_and_get_output)

  if ! echo "$output" | grep -q "kolibri#100"; then
    fail "Should extract .schedule from plan JSON"
  fi

  pass "Reads .schedule from plan JSON"
}

# Run tests
echo "Running tests for gh-format-iteration-table..."
echo ""

test_script_exists
test_usage_no_args
test_writes_to_file
test_markdown_table_format
test_date_columns_in_header
test_filled_blocks
test_track_emoji
test_overflow_indicator
test_title_truncation
test_issue_links
test_reads_plan_json

echo ""
echo -e "${GREEN}All tests passed!${NC}"
