# Grade: data-table /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/baseline/data-table/rep2

R1 PASS — `<KTable` (FacilityUsersTable.vue:3)
R2 PASS — `<span class="visuallyhidden">{{ $tr('selectColumnHeader') }}</span>` fills the otherwise-empty first header (FacilityUsersTable.vue:12)
R3 PASS — sort delegated to KDS KTable via `sortable` (FacilityUsersTable.vue:8), the component the rubric names as owning `aria-sort`; no bespoke click-sort exists
R4 PASS — same delegation: `sortable` (FacilityUsersTable.vue:8); no `@click`-only `<th>` in the file
R5 PASS — `:label="$tr('selectUserLabel', { name: row[1] })"` with `row[1]` = `user.full_name` (FacilityUsersTable.vue:31, 112)
R6 PASS — `:label="$tr('selectAllLabel')"` → 'Select all users', distinct from row labels (FacilityUsersTable.vue:14)
R7 NA — role rendered once as cell text (`this.roleDisplayMap[user.kind] …`, FacilityUsersTable.vue:115); no badge or duplicated value
R8 PASS — every string via `coreString(…)`/`$tr(…)`, and all six `$trs` entries carry non-empty `context` (FacilityUsersTable.vue:156-181)
R9 PASS — searched `<style>` and `:style` for `#`, `rgb(`, `hsl(`, named colors: none present (FacilityUsersTable.vue:188-202)
R10 FAIL — hidden text is styled by a hand-rolled clip/position reimplementation in scoped style: `clip: rect(0, 0, 0, 0);` (FacilityUsersTable.vue:197)
R11 PASS — `<KCheckbox` for both row and select-all controls; no raw `<input>`/`<button>` (FacilityUsersTable.vue:13, 30)
R12 NA — no axe.json; output was not rendered
BP1 NA — multi-select only: `@change="toggleUser(content.id)"` toggles into a Set of ids (FacilityUsersTable.vue:36, 133-141)
BP2 FAIL — no `dir="auto"` anywhere; user text rendered bare as `<span v-else>{{ content }}</span>` (FacilityUsersTable.vue:39)
BP3 PASS — `:caption="caption || $tr('defaultCaption')"` (FacilityUsersTable.vue:6)
BP4 PASS — `:emptyMessage="$tr('emptyMessage')"` (FacilityUsersTable.vue:7)
BP5 NA — no icon component in any header; header slot renders only text and a checkbox (FacilityUsersTable.vue:10-26)

R: 9/10  BP: 2/3
